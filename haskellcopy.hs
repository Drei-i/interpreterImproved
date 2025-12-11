{-# LANGUAGE OverloadedStrings #-}
module Main where

import qualified Data.Map as M
import qualified Data.List as List
import Data.Char (isSpace, isDigit, isAlpha, isAlphaNum)
import Control.Monad.State as S
import Control.Monad.Except
import Graphics.UI.WX
import Text.Read (readMaybe)
import Data.Maybe (fromMaybe)
import Data.IORef
import Graphics.UI.Threepenny.Core hiding (get)

------------------------------------------------------------
-- Types
------------------------------------------------------------

type VarMap = M.Map String Double
type EvalResult = VarMap -> (Either String Double, VarMap)

data TokenType = TokNone | TokNumber | TokVariable | TokOp | TokMod | TokPow | TokLParen | TokRParen | TokEnd
    deriving (Eq, Show)

data Token = Token
    { tokenType :: TokenType
    , tokenText :: String
    , tokenNum :: Double
    , tokenOp :: Char
    } deriving (Show)

data Tokenizer = Tokenizer
    { input :: String
    , pos :: Int
    , current :: Token
    }

------------------------------------------------------------
-- Variable helpers
------------------------------------------------------------

getVar :: String -> VarMap -> (Double, Bool)
getVar name vars = case M.lookup name vars of
    Just val -> (val, True)
    Nothing -> (0.0, False)

setVar :: String -> Double -> VarMap -> VarMap
setVar name val = M.insert name val

------------------------------------------------------------
-- Tokenizer
------------------------------------------------------------

nextToken :: Tokenizer -> Tokenizer
nextToken tz@Tokenizer{input=inp, pos=p}
    | p >= length inp = tz{current = Token TokEnd "" 0.0 ' '}
    | otherwise = case skipWhitespace inp p of
        (newPos, c)
            | newPos >= length inp -> tz{pos=newPos, current=Token TokEnd "" 0.0 ' '}
            | isDigit c || c == '.' -> parseNumber tz newPos
            | isAlpha c             -> parseVariable tz newPos
            | c `elem` ("+-*/" :: String)       -> tz{pos=newPos+1, current=Token TokOp "" 0.0 c}
            | c == '%'              -> tz{pos=newPos+1, current=Token TokMod "" 0.0 ' '}
            | c == '^'              -> tz{pos=newPos+1, current=Token TokPow "" 0.0 ' '}
            | c == '('              -> tz{pos=newPos+1, current=Token TokLParen "" 0.0 ' '}
            | c == ')'              -> tz{pos=newPos+1, current=Token TokRParen "" 0.0 ' '}
            | otherwise             -> tz{pos=newPos+1, current=Token TokNone "" 0.0 ' '}

skipWhitespace :: String -> Int -> (Int, Char)
skipWhitespace inp p
    | p >= length inp     = (p, ' ')
    | isSpace (inp !! p)  = skipWhitespace inp (p+1)
    | otherwise           = (p, inp !! p)

parseNumber :: Tokenizer -> Int -> Tokenizer
parseNumber tz@Tokenizer{input=inp} start =
    let (numStr, newPos) = takeWhileNumeric inp start
        num = fromMaybe 0.0 (readMaybe numStr)
    in tz{pos=newPos, current=Token TokNumber numStr num ' '}

takeWhileNumeric :: String -> Int -> (String, Int)
takeWhileNumeric inp p
    | p >= length inp = ("", p)
    | otherwise =
        let c = inp !! p
        in if isDigit c || c == '.'
           then let (rest, pos2) = takeWhileNumeric inp (p+1)
                in (c:rest, pos2)
           else ("", p)

parseVariable :: Tokenizer -> Int -> Tokenizer
parseVariable tz@Tokenizer{input=inp} start =
    let (varStr, pos2) = takeWhileVar inp start
    in tz{pos=pos2, current=Token TokVariable varStr 0.0 ' '}

takeWhileVar :: String -> Int -> (String, Int)
takeWhileVar inp p
    | p >= length inp = ("", p)
    | otherwise =
        let c = inp !! p
        in if isAlphaNum c || c == '_'
           then let (rest, pos2) = takeWhileVar inp (p+1)
                in (c:rest, pos2)
           else ("", p)

------------------------------------------------------------
-- Parser / Evaluator
------------------------------------------------------------

parseExpression :: Tokenizer -> EvalResult
parseExpression tz vars =
    let (val, vars1) = parseTerm tz vars
    in case val of
        Right v  -> parseExpression' v tz vars1
        Left err -> (Left err, vars1)

parseExpression' :: Double -> Tokenizer -> EvalResult
parseExpression' val tz vars
    | tokenType (current tz) == TokOp
    , tokenOp (current tz) `elem` ("+-" :: String) =
        let op = tokenOp (current tz)
            tz' = nextToken tz
            (rhs, vars1) = parseTerm tz' vars
        in case rhs of
            Right r ->
                let newVal = if op == '+' then val + r else val - r
                in parseExpression' newVal (nextToken tz') vars1
            Left err -> (Left err, vars1)
    | otherwise = (Right val, vars)

parseTerm :: Tokenizer -> EvalResult
parseTerm tz vars =
    let (val, vars1) = parsePower tz vars
    in case val of
        Right v  -> parseTerm' v tz vars1
        Left err -> (Left err, vars1)

parseTerm' :: Double -> Tokenizer -> EvalResult
parseTerm' val tz vars
    | tokenType (current tz) == TokOp && tokenOp (current tz) `elem` ("*/" :: String)
      || tokenType (current tz) == TokMod =
        let op = if tokenType (current tz) == TokMod then '%' else tokenOp (current tz)
            tz' = nextToken tz
            (rhs, vars1) = parsePower tz' vars
        in case rhs of
            Right r ->
                if op == '*'
                then parseTerm' (val * r) (nextToken tz') vars1
                else if op == '/'
                     then if r /= 0
                          then parseTerm' (val / r) (nextToken tz') vars1
                          else (Left "Division by zero!", vars1)
                     else -- Must be '%'
                          if r /= 0
                          then parseTerm' (fromIntegral (round val `mod` round r)) (nextToken tz') vars1
                          else (Left "Modulo by zero!", vars1)
            Left err -> (Left err, vars1)
    | otherwise = (Right val, vars)

parsePower :: Tokenizer -> EvalResult
parsePower tz vars =
    let (val, vars1) = parseFactor tz vars
    in case val of
        Right v  -> parsePower' v tz vars1
        Left err -> (Left err, vars1)

parsePower' :: Double -> Tokenizer -> EvalResult
parsePower' val tz vars
    | tokenType (current tz) == TokPow =
        let tz' = nextToken tz
            (rhs, vars1) = parseFactor tz' vars
        in case rhs of
            Right r -> parsePower' (val ** r) (nextToken tz') vars1
            Left err -> (Left err, vars1)
    | otherwise = (Right val, vars)

parseFactor :: Tokenizer -> EvalResult
parseFactor tz vars = case current tz of
    Token TokNumber _ num _ -> (Right num, vars)

    Token TokVariable text _ _
        | text `elem` ["sin","cos","tan","cotan","cosin","square","power"]
            -> parseFunction text (nextToken tz) vars

        | text == "show" ->
            let tz' = nextToken tz
                (v, vars1) = parseExpression tz' vars
            in (v, vars1)

        | otherwise ->
            let (val, ok) = getVar text vars
            in if ok then (Right val, vars)
                     else (Left $ "Undefined variable: " ++ text, vars)

    Token TokLParen _ _ _ ->
        let tz' = nextToken tz
            (val, vars1) = parseExpression tz' vars
        in case val of
            Right v ->
                if tokenType (current tz') == TokRParen
                then (Right v, vars1)
                else (Left "Missing closing parenthesis", vars1)
            Left err -> (Left err, vars1)

    _ -> (Left "Unexpected token", vars)

parseFunction :: String -> Tokenizer -> EvalResult
parseFunction func tz vars =
    let (arg1, vars1) = parseExpression tz vars
    in case arg1 of
        Left err -> (Left err, vars1)
        Right a1 ->
            if func == "power"
            then let (arg2, vars2) = parseExpression (nextToken tz) vars1
                 in case arg2 of
                     Right a2 -> (Right (a1 ** a2), vars2)
                     Left err -> (Left err, vars2)
            else let result =
                        case func of
                            "sin"    -> sin a1
                            "cos"    -> cos a1
                            "tan"    -> tan a1
                            "cotan"  -> if tan a1 /= 0 then 1 / tan a1 else error "Division by zero"
                            "cosin"  -> cos a1
                            "square" -> a1 * a1
                            _        -> a1
                 in (Right result, vars1)

------------------------------------------------------------
-- Statements
------------------------------------------------------------

stripComments :: String -> String
stripComments stmt = reverse $ dropWhile isSpace $ reverse $ takeWhile (/= '#') stmt

processStatement :: String -> VarMap -> (Maybe Double, String, VarMap)
processStatement stmt vars =
    let stmt1 = stripComments stmt
        stmt2 = dropWhile isSpace stmt1
    in if null stmt2
       then (Nothing, "", vars)
       else case break (== '=') stmt2 of
            (var, '=':valStr) ->
                let trimmedVar = reverse $ dropWhile isSpace $ reverse var
                    trimmedVal = dropWhile isSpace valStr
                    tz  = Tokenizer trimmedVal 0 (Token TokEnd "" 0 ' ')
                    tz' = nextToken tz
                    (res, vars') = parseExpression tz' vars
                in case res of
                    Right val ->
                        let varsFinal = setVar trimmedVar val vars'
                        in (Just val, "", varsFinal)
                    Left err -> (Nothing, "Error evaluating assignment: " ++ err, vars')
            _ ->
                let tz  = Tokenizer stmt2 0 (Token TokEnd "" 0 ' ')
                    tz' = nextToken tz
                    (res, vars') = parseExpression tz' vars
                in case res of
                    Right v  -> (Just v, stmt2 ++ " = " ++ show v, vars')
                    Left err -> (Nothing, stmt2 ++ " = Error: " ++ err, vars')

        ------------------------------------------------------------
        -- Helpers for GUI processing
        ------------------------------------------------------------

        processLines :: [String] -> VarMap -> ([String], VarMap)
        processLines stmts vars0 = foldl step ([], vars0) stmts
            where
                step (acc, vs) stmt =
                        let trimmed = dropWhile isSpace stmt
                        in if null trimmed || head trimmed == '#'
                             then (acc, vs)
                             else let (_, out, vs') = processStatement stmt vs
                                        in (if null out then acc else out : acc, vs')


------------------------------------------------------------
-- GUI
------------------------------------------------------------
------------------------------------------------------------
-- GUI using wxHaskell
------------------------------------------------------------

main :: IO ()
main = start gui

gui :: IO ()
gui = do
    f <- frame [text := "Miniature Programming Language", size := sz 600 600]

    -- Controls
    lineNumbers <- textCtrl f [text := "", wrap := WrapNone, enabled := False, font := fontFixed]
    inputText   <- textCtrl f [text := "", wrap := WrapNone, font := fontFixed]
    runButton   <- button f [text := "Run"]
    clearButton <- button f [text := "Clear Output"]
    outputText  <- textCtrl f [text := "", wrap := WrapNone, enabled := False, font := fontFixed]
    varTable    <- textCtrl f [text := "", wrap := WrapNone, enabled := False, font := fontFixed]

    varsRef <- newIORef M.empty

    let updateLineNumbers = do
            txt <- get inputText text
            let ls = List.lines txt
            set lineNumbers [text := unlines (map show [1..length ls])]

        updateVarTable = do
            vars <- readIORef varsRef
            set varTable [text := unlines (map (\(n,v) -> n ++ " = " ++ show v) (M.toList vars))]

    -- Handlers
    on runButton command $ \_ -> do
        set outputText [text := ""]
        txt <- get inputText text
        vars <- readIORef varsRef
        let (outLines, newVars) = processLines (List.lines txt) vars
            output = unlines $ reverse $ filter (not . null) outLines
        writeIORef varsRef newVars
        set outputText [text := output]
        updateLineNumbers
        updateVarTable

    on clearButton command $ \_ -> set outputText [text := ""]

    -- Keep line numbers in sync when input changes
    on inputText keyboard $ \_ -> updateLineNumbers
    updateLineNumbers

    -- Layout
    set f [layout := margin 10 $ column 5
        [ row 5 [minsize (sz 50 120) $ widget lineNumbers, fill $ widget inputText, widget runButton]
        , widget clearButton
        , widget outputText
        , widget varTable
        ]]

