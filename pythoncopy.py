import tkinter as tk
from tkinter import messagebox, scrolledtext
import re
import math
from enum import IntEnum

MAX_VARS = 64

# --- Token Types ---
class ExprTokenType(IntEnum):
    TOK_NONE = 0
    TOK_NUMBER = 1
    TOK_VARIABLE = 2
    TOK_OP = 3
    TOK_LPAREN = 4
    TOK_RPAREN = 5
    TOK_END = 6

# --- Variable Storage ---
vars = {}  # Dictionary to store variables: {name: value}

# --- Variable Functions ---
def getVar(name):
    found = name in vars
    return vars.get(name, 0.0), found

def setVar(name, val):
    if name in vars:
        vars[name] = val
    elif len(vars) < MAX_VARS:
        vars[name] = val

# --- Tokenizer ---
class Token:
    def __init__(self):
        self.type = ExprTokenType.TOK_NONE
        self.text = ""
        self.num = 0.0
        self.op = ""

class Tokenizer:
    def __init__(self, input_str):
        self.input = input_str
        self.pos = 0
        self.current = Token()
        self.nextToken()
    
    def nextToken(self):
        # Skip whitespace
        while self.pos < len(self.input) and self.input[self.pos].isspace():
            self.pos += 1
        
        if self.pos >= len(self.input):
            self.current.type = ExprTokenType.TOK_END
            return
        
        c = self.input[self.pos]
        
        if c.isdigit() or c == '.':
            # Number
            buf = ""
            while self.pos < len(self.input) and (self.input[self.pos].isdigit() or self.input[self.pos] == '.'):
                buf += self.input[self.pos]
                self.pos += 1
            self.current.type = ExprTokenType.TOK_NUMBER
            try:
                self.current.num = float(buf)
            except ValueError:
                self.current.num = 0.0
        elif c.isalpha():
            # Variable
            buf = ""
            while self.pos < len(self.input) and (self.input[self.pos].isalnum() or self.input[self.pos] == '_'):
                buf += self.input[self.pos]
                self.pos += 1
            self.current.type = ExprTokenType.TOK_VARIABLE
            self.current.text = buf
        elif c in ['+', '-', '*', '/', ',']:
            self.current.type = ExprTokenType.TOK_OP
            self.current.op = c
            self.pos += 1
        elif c == '(':
            self.current.type = ExprTokenType.TOK_LPAREN
            self.pos += 1
        elif c == ')':
            self.current.type = ExprTokenType.TOK_RPAREN
            self.pos += 1
        else:
            self.current.type = ExprTokenType.TOK_NONE
            self.pos += 1

# --- Parser/Evaluator (recursive descent) ---
def parseExpression(tz):
    val = parseTerm(tz)
    while tz.current.type == ExprTokenType.TOK_OP and tz.current.op in ['+', '-']:
        op = tz.current.op
        tz.nextToken()
        rhs = parseTerm(tz)
        if op == '+':
            val += rhs
        elif op == '-':
            val -= rhs
    return val

def parseTerm(tz):
    val = parseFactor(tz)
    while tz.current.type == ExprTokenType.TOK_OP and tz.current.op in ['*', '/']:
        op = tz.current.op
        tz.nextToken()
        rhs = parseFactor(tz)
        if op == '*':
            val *= rhs
        elif op == '/':
            if rhs != 0:
                val /= rhs
            else:
                messagebox.showerror("Error", "Division by zero!")
    return val

def parseFactor(tz):
    val = 0.0
    if tz.current.type == ExprTokenType.TOK_NUMBER:
        val = tz.current.num
        tz.nextToken()
    elif tz.current.type == ExprTokenType.TOK_VARIABLE:
        # Handle math functions: sin, cos, tan, cotan, cosin, square, power
        if tz.current.text in ["sin", "cos", "tan", "cotan", "cosin", "square", "power"]:
            func = tz.current.text
            tz.nextToken()
            # Skip whitespace and get argument(s)
            arg1 = parseExpression(tz)
            arg2 = 0
            # For power, get second argument (space-separated)
            if func == "power":
                arg2 = parseExpression(tz)
            
            if func == "sin":
                val = math.sin(arg1)
            elif func == "cos":
                val = math.cos(arg1)
            elif func == "tan":
                val = math.tan(arg1)
            elif func == "cotan":
                tanVal = math.tan(arg1)
                if tanVal != 0:
                    val = 1.0 / tanVal
                else:
                    messagebox.showerror("Error", "Division by zero in cotan!")
            elif func == "cosin":
                val = math.cos(arg1)  # Assuming cosin means cosine
            elif func == "square":
                val = arg1 * arg1
            elif func == "power":
                val = math.pow(arg1, arg2)
        elif tz.current.text == "show":
            tz.nextToken()
            # Skip whitespace and get expression to show
            val = parseExpression(tz)
            messagebox.showinfo("Show", str(val))
        else:
            val, found = getVar(tz.current.text)
            if not found:
                messagebox.showerror("Error", "Undefined variable!")
            tz.nextToken()
    elif tz.current.type == ExprTokenType.TOK_LPAREN:
        tz.nextToken()
        val = parseExpression(tz)
        if tz.current.type == ExprTokenType.TOK_RPAREN:
            tz.nextToken()
    return val

# --- Strip comments from statement ---
def stripComments(stmt):
    idx = stmt.find('#')
    if idx != -1:
        stmt = stmt[:idx]
    return stmt.rstrip()

# --- Process a statement ---
def processStatement(stmt):
    stmt = stripComments(stmt)
    
    # Skip if empty after comment removal
    if not stmt.strip():
        return None, ""
    
    # Assignment: x = value
    match = re.match(r'^\s*(\w+)\s*=\s*(-?\d+\.?\d*)\s*$', stmt)
    if match:
        varName = match.group(1).strip()
        val = float(match.group(2))
        setVar(varName, val)
        # Don't output assignments - they only update the variable table
        return val, ""
    else:
        # Expression evaluation
        tz = Tokenizer(stmt)
        result = parseExpression(tz)
        # Only output arithmetic expressions
        return result, f"{stmt} = {result:g}"

# --- Update variable table display ---
def updateVarTable(varTable):
    text = ""
    for name, value in vars.items():
        text += f"'{name}' = {value:g}\n"
    varTable.config(state=tk.NORMAL)
    varTable.delete(1.0, tk.END)
    varTable.insert(1.0, text)
    varTable.config(state=tk.DISABLED)

# --- Update line numbers ---
def updateLineNumbers(lineNumbers, inputText):
    lines = inputText.split('\n')
    lineCount = len(lines)
    
    lineNumText = ""
    for i in range(1, lineCount + 1):
        lineNumText += f"{i}\n"
    
    lineNumbers.config(state=tk.NORMAL)
    lineNumbers.delete(1.0, tk.END)
    lineNumbers.insert(1.0, lineNumText)
    lineNumbers.config(state=tk.DISABLED)

# --- GUI Application ---
class ExpressionInterpreter:
    def __init__(self, root):
        self.root = root
        self.root.title("Miniature Programming Language")
        self.root.geometry("500x450")
        self.root.minsize(200, 200)
        
        # VS Code dark theme colors
        self.bgColor = "#1e1e1e"
        self.textColor = "#d4d4d4"
        self.labelColor = "#9cdcfe"
        self.lineNumColor = "#808080"
        self.btnColor = "#2d2d2d"
        
        # Configure root background
        self.root.configure(bg=self.bgColor)
        
        # Create widgets
        self.createWidgets()
    
    def createWidgets(self):
        # Fonts
        self.codeFont = ("Consolas", 10)
        self.labelFont = ("Segoe UI", 9, "bold")
        
        # Input section
        self.labelInput = tk.Label(self.root, text="Input", bg=self.bgColor, fg=self.labelColor, font=self.labelFont)
        self.labelInput.place(x=10, y=10, width=100, height=20)
        
        # Line numbers
        self.lineNumbers = tk.Text(self.root, wrap=tk.NONE, state=tk.DISABLED, bg=self.bgColor, 
                                   fg=self.lineNumColor, font=self.codeFont, width=4, relief=tk.FLAT,
                                   borderwidth=1, highlightthickness=1, highlightbackground="#3e3e3e")
        self.lineNumbers.place(x=10, y=30, height=120)
        
        # Input text box
        self.inputText = tk.Text(self.root, wrap=tk.WORD, bg=self.bgColor, fg=self.textColor, 
                                 font=self.codeFont, relief=tk.FLAT, borderwidth=1, 
                                 highlightthickness=1, highlightbackground="#3e3e3e", insertbackground=self.textColor)
        self.inputText.place(x=60, y=30, width=350, height=120)
        self.inputText.bind('<KeyRelease>', self.onInputChange)
        self.inputText.bind('<Button-1>', self.onInputChange)
        self.inputText.bind('<MouseWheel>', self.syncScroll)
        
        # Output section
        self.labelOutput = tk.Label(self.root, text="Output", bg=self.bgColor, fg=self.labelColor, font=self.labelFont)
        self.labelOutput.place(x=10, y=160, width=100, height=20)
        
        self.outputText = tk.Text(self.root, wrap=tk.WORD, state=tk.DISABLED, bg=self.bgColor, 
                                  fg=self.textColor, font=self.codeFont, relief=tk.FLAT, borderwidth=1,
                                  highlightthickness=1, highlightbackground="#3e3e3e")
        self.outputText.place(x=10, y=180, width=440, height=120)
        
        # Variables section
        self.labelVars = tk.Label(self.root, text="Variables", bg=self.bgColor, fg=self.labelColor, font=self.labelFont)
        self.labelVars.place(x=10, y=310, width=100, height=20)
        
        self.varTable = tk.Text(self.root, wrap=tk.WORD, state=tk.DISABLED, bg=self.bgColor, 
                                fg=self.textColor, font=self.codeFont, relief=tk.FLAT, borderwidth=1,
                                highlightthickness=1, highlightbackground="#3e3e3e")
        self.varTable.place(x=10, y=330, width=440, height=90)
        
        # Buttons
        self.runButton = tk.Button(self.root, text="Run", command=self.onRun, bg=self.btnColor, 
                                  fg=self.textColor, font=self.labelFont, relief=tk.FLAT,
                                  activebackground="#3d3d3d", activeforeground=self.textColor)
        self.runButton.place(x=420, y=30, width=80, height=32)
        
        self.clearButton = tk.Button(self.root, text="Clear Output", command=self.onClear, bg=self.btnColor,
                                    fg=self.textColor, font=self.labelFont, relief=tk.FLAT,
                                    activebackground="#3d3d3d", activeforeground=self.textColor)
        self.clearButton.place(x=420, y=70, width=80, height=32)
        
        # Initialize line numbers
        self.updateLineNumbers()
    
    def updateLineNumbers(self):
        inputText = self.inputText.get(1.0, tk.END)
        lines = inputText.split('\n')
        lineCount = len(lines) if lines[-1] else len(lines) - 1
        
        lineNumText = ""
        for i in range(1, lineCount + 1):
            lineNumText += f"{i}\n"
        
        self.lineNumbers.config(state=tk.NORMAL)
        self.lineNumbers.delete(1.0, tk.END)
        self.lineNumbers.insert(1.0, lineNumText)
        self.lineNumbers.config(state=tk.DISABLED)
    
    def syncScroll(self, event=None):
        # Sync line numbers scroll with input
        try:
            # Get first visible line of input
            inputFirstLine = self.inputText.index("@0,0").split('.')[0]
            # Scroll line numbers to match
            self.lineNumbers.see(f"{inputFirstLine}.0")
        except:
            pass
    
    def onInputChange(self, event=None):
        self.updateLineNumbers()
        self.syncScroll()
        return None
    
    def onRun(self):
        # Clear output immediately
        self.outputText.config(state=tk.NORMAL)
        self.outputText.delete(1.0, tk.END)
        self.outputText.config(state=tk.DISABLED)
        
        inputText = self.inputText.get(1.0, tk.END).strip()
        
        if not inputText:
            updateVarTable(self.varTable)
            return
        
        # Process each line/statement
        outputLines = []
        statements = inputText.split('\n')
        
        for stmt in statements:
            stmt = stmt.strip()
            if not stmt or stmt.startswith('#'):
                continue
            
            try:
                result, outputLine = processStatement(stmt)
                if outputLine:  # Only add non-empty output (assignments return empty)
                    outputLines.append(outputLine)
            except Exception as e:
                outputLines.append(f"{stmt} = Error: {str(e)}")
        
        if outputLines:
            self.outputText.config(state=tk.NORMAL)
            self.outputText.insert(1.0, "\n".join(outputLines))
            self.outputText.config(state=tk.DISABLED)
        
        updateVarTable(self.varTable)
    
    def onClear(self):
        self.outputText.config(state=tk.NORMAL)
        self.outputText.delete(1.0, tk.END)
        self.outputText.config(state=tk.DISABLED)

# --- Main Entry Point ---
def main():
    root = tk.Tk()
    app = ExpressionInterpreter(root)
    root.mainloop()

if __name__ == "__main__":
    main()
