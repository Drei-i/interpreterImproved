import tkinter as tk
from tkinter import messagebox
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
vars = {"PI": math.pi}

def getVar(name):
    if name in vars:
        return vars[name]
    raise Exception(f"Undefined variable '{name}'")

def setVar(name, val):
    if name in vars:
        vars[name] = val
    elif len(vars) < MAX_VARS:
        vars[name] = val

# --- Tokenizer and Parser ---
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
        while self.pos < len(self.input) and self.input[self.pos].isspace():
            self.pos += 1
        if self.pos >= len(self.input):
            self.current.type = ExprTokenType.TOK_END
            return
        c = self.input[self.pos]
        if c.isdigit() or c == '.':
            buf = ""
            while self.pos < len(self.input) and (self.input[self.pos].isdigit() or self.input[self.pos] == '.'):
                buf += self.input[self.pos]
                self.pos += 1
            self.current.type = ExprTokenType.TOK_NUMBER
            try: self.current.num = float(buf)
            except: self.current.num = 0.0
        elif c.isalpha():
            buf = ""
            while self.pos < len(self.input) and (self.input[self.pos].isalnum() or self.input[self.pos] == '_'):
                buf += self.input[self.pos]
                self.pos += 1
            self.current.type = ExprTokenType.TOK_VARIABLE
            self.current.text = buf
        elif c in ['+', '-', '*', '/', ',', '%', '^']:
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

def parseExpression(tz):
    val = parseTerm(tz)
    while tz.current.type == ExprTokenType.TOK_OP and tz.current.op in ['+', '-']:
        op = tz.current.op
        tz.nextToken()
        rhs = parseTerm(tz)
        val += rhs if op == '+' else -rhs
    return val

def parseTerm(tz):
    val = parseFactor(tz)
    while tz.current.type == ExprTokenType.TOK_OP and tz.current.op in ['*', '/', '%']:
        op = tz.current.op
        tz.nextToken()
        rhs = parseFactor(tz)
        if op == '*': val *= rhs
        elif op == '/': val = val/rhs if rhs !=0 else messagebox.showerror("Error","Division by zero!")
        elif op == '%': val = val%rhs if rhs !=0 else messagebox.showerror("Error","Modulo by zero!")
    return val

def parseFactor(tz):
    val = parsePower(tz)
    return val

def parsePower(tz):
    val = parseUnary(tz)
    while tz.current.type == ExprTokenType.TOK_OP and tz.current.op == '^':
        tz.nextToken()
        val **= parseUnary(tz)
    return val

def parseUnary(tz):
    if tz.current.type == ExprTokenType.TOK_OP and tz.current.op == '-':
        tz.nextToken()
        return -parseUnary(tz)
    return parsePrimary(tz)

def parsePrimary(tz):
    val = 0.0
    if tz.current.type == ExprTokenType.TOK_NUMBER:
        val = tz.current.num
        tz.nextToken()
    elif tz.current.type == ExprTokenType.TOK_VARIABLE:
        name = tz.current.text
        if name in ["sin","cos","tan","cotan","cosin","square","power","sqrt","cbrt"]:
            func = name
            tz.nextToken()
            if tz.current.type==ExprTokenType.TOK_LPAREN:
                tz.nextToken()
                arg1=parseExpression(tz)
                arg2=None
                if func=="power" and tz.current.type==ExprTokenType.TOK_OP and tz.current.op==',':
                    tz.nextToken()
                    arg2=parseExpression(tz)
                if tz.current.type==ExprTokenType.TOK_RPAREN:
                    tz.nextToken()
            else:
                arg1=parseExpression(tz)
                arg2=parseExpression(tz) if func=="power" else None
            if func=="sin": val=math.sin(arg1)
            elif func=="cos" or func=="cosin": val=math.cos(arg1)
            elif func=="tan": val=math.tan(arg1)
            elif func=="cotan": val=1.0/math.tan(arg1) if math.tan(arg1)!=0 else 0
            elif func=="square": val=arg1*arg1
            elif func=="power": val=math.pow(arg1,arg2)
            elif func=="sqrt": val=math.sqrt(arg1)
            elif func=="cbrt": val=math.pow(arg1,1/3)
        elif name=="show":
            tz.nextToken()
            val=parseExpression(tz)
            messagebox.showinfo("Show",str(val))
        else:
            val=getVar(name)
            tz.nextToken()
    elif tz.current.type==ExprTokenType.TOK_LPAREN:
        tz.nextToken()
        val=parseExpression(tz)
        if tz.current.type==ExprTokenType.TOK_RPAREN:
            tz.nextToken()
    return val

# --- Strip comments ---
def stripComments(stmt):
    idx = stmt.find('#')
    if idx!=-1: stmt=stmt[:idx]
    return stmt.rstrip()

# --- Process statement ---
def processStatement(stmt):
    stmt = stripComments(stmt)
    if not stmt.strip(): return None,""
    match=re.match(r'^\s*(\w+)\s*=\s*(.+)$',stmt)
    if match:
        varName=match.group(1).strip()
        expr=match.group(2).strip()
        tz=Tokenizer(expr)
        val=parseExpression(tz)
        setVar(varName,val)
        return val,f"{varName} = {val}"
    tz=Tokenizer(stmt)
    val=parseExpression(tz)
    return val,f"{stmt} = {val}"

# --- Update variable table ---
def updateVarTable(varTable):
    text=""
    for name,value in vars.items():
        text+=f"{name} = {value}\n"
    varTable.config(state=tk.NORMAL)
    varTable.delete(1.0,tk.END)
    varTable.insert(1.0,text)
    varTable.config(state=tk.DISABLED)

# --- Update line numbers ---
def updateLineNumbers(lineNumbers,inputText):
    lines=inputText.split('\n')
    lineCount=len(lines)
    if lines and lines[-1]=="": lineCount-=1
    lineNumText=""
    for i in range(1,lineCount+1):
        lineNumText+=f"{i}\n"
    lineNumbers.config(state=tk.NORMAL)
    lineNumbers.delete(1.0,tk.END)
    lineNumbers.insert(1.0,lineNumText)
    lineNumbers.config(state=tk.DISABLED)

# --- GUI ---
class ExpressionInterpreter:
    def __init__(self,root):
        self.root=root
        self.root.title("Miniature Programming Language")
        self.bgColor="#1e1e1e"
        self.textColor="#d4d4d4"
        self.labelColor="#9cdcfe"
        self.lineNumColor="#808080"
        self.btnColor="#2d2d2d"
        self.root.configure(bg=self.bgColor)
        self.createWidgets()
        self.root.bind("<Configure>", self.onResize)

    def createWidgets(self):
        font=("Consolas",10)
        lblFont=("Segoe UI",9,"bold")
        self.root.grid_columnconfigure(0,weight=1)
        self.root.grid_columnconfigure(1,weight=1)

        # LEFT FRAME: Input, Output, Variables
        self.leftFrame=tk.Frame(self.root,bg=self.bgColor)
        self.leftFrame.grid(row=0,column=0,sticky='nsew')
        self.root.grid_rowconfigure(0,weight=1)
        self.leftFrame.grid_rowconfigure(1,weight=1)
        self.leftFrame.grid_rowconfigure(3,weight=1)
        self.leftFrame.grid_rowconfigure(5,weight=1)

        self.labelInput=tk.Label(self.leftFrame,text="Input",bg=self.bgColor,fg=self.labelColor,font=lblFont)
        self.labelInput.grid(row=0,column=0,sticky='w', padx=5,pady=2)
        self.lineNumbers=tk.Text(self.leftFrame,wrap=tk.NONE,state=tk.DISABLED,bg=self.bgColor,fg=self.lineNumColor,font=font,width=4,
                                relief=tk.FLAT,borderwidth=1,highlightthickness=1,highlightbackground="#3e3e3e")
        self.lineNumbers.grid(row=1,column=0,sticky='ns', padx=5,pady=5)
        self.inputText=tk.Text(self.leftFrame,wrap=tk.WORD,bg=self.bgColor,fg=self.textColor,font=font,relief=tk.FLAT,
                               borderwidth=1,highlightthickness=1,highlightbackground="#3e3e3e",insertbackground=self.textColor)
        self.inputText.grid(row=1,column=1,sticky='nsew', padx=(0,5), pady=5)
        self.inputText.bind('<KeyRelease>',self.onInputChange)
        self.inputText.bind('<Button-1>',self.onInputChange)
        self.inputText.bind('<MouseWheel>',self.syncScroll)

        # Output
        self.labelOutput=tk.Label(self.leftFrame,text="Output",bg=self.bgColor,fg=self.labelColor,font=lblFont)
        self.labelOutput.grid(row=2,column=0,columnspan=2,sticky='w', padx=5,pady=2)
        self.outputText=tk.Text(self.leftFrame,wrap=tk.WORD,state=tk.DISABLED,bg=self.bgColor,fg=self.textColor,font=font,
                                relief=tk.FLAT,borderwidth=1,highlightthickness=1,highlightbackground="#3e3e3e")
        self.outputText.grid(row=3,column=0,columnspan=2,sticky='nsew', padx=5,pady=5)

        # Variables
        self.labelVars=tk.Label(self.leftFrame,text="Variables",bg=self.bgColor,fg=self.labelColor,font=lblFont)
        self.labelVars.grid(row=4,column=0,columnspan=2,sticky='w', padx=5,pady=2)
        self.varTable=tk.Text(self.leftFrame,wrap=tk.WORD,state=tk.DISABLED,bg=self.bgColor,fg=self.textColor,font=font,
                              relief=tk.FLAT,borderwidth=1,highlightthickness=1,highlightbackground="#3e3e3e")
        self.varTable.grid(row=5,column=0,columnspan=2,sticky='nsew', padx=5,pady=5)

        # RIGHT FRAME: Manual
        self.manualBox=tk.Text(self.root,wrap=tk.WORD,bg="#2b2b2b",fg="#9acd32",font=font,relief=tk.FLAT,borderwidth=1,highlightthickness=1,highlightbackground="#3e3e3e")
        self.manualBox.grid(row=0,column=1,sticky='nsew', padx=5,pady=5)
        manualText="""User Manual:

Arithmetic:
# Assign numbers and expressions to variables
x = 10 + 5          # x will be 15
y = x * 2           # y will be 30
10 % 3              # Output: 1 (Modulo)
2 ^ 3               # Output: 8 (Power)

Logic:
5 > 3               # Output: True
x == 10             # Output: False
1 and 0             # Output: 0 (logical AND)
not 1               # Output: 0 (logical NOT)

Math Functions:
sin(PI)             # Output: 0.0
cos(0)              # Output: 1.0
sqrt(16)            # Output: 4.0
cbrt(27)            # Output: 3.0
power(2,4)          # Output: 16.0
square(5)           # Output: 25

Commands:
show x              # Pops up a message showing value of x
show y              # Pops up a message showing value of y

Variables:
# You can assign variables and reuse them
a = 10
b = a * 2
show b              # Pops up 20

Comments:
# Anything after '#' is ignored by the interpreter
# Example:
# This is a comment

"""
        self.manualBox.insert(1.0,manualText)
        self.manualBox.config(state=tk.DISABLED)

        self.updateLineNumbers()

    def updateLineNumbers(self):
        inputText=self.inputText.get(1.0,tk.END)
        updateLineNumbers(self.lineNumbers,inputText)

    def syncScroll(self,event=None):
        try:
            inputFirstLine=self.inputText.index("@0,0").split('.')[0]
            self.lineNumbers.see(f"{inputFirstLine}.0")
        except: pass

    def onInputChange(self,event=None):
        self.updateLineNumbers()
        self.syncScroll()

    def onRun(self):
        self.outputText.config(state=tk.NORMAL)
        self.outputText.delete(1.0,tk.END)
        inputText=self.inputText.get(1.0,tk.END).splitlines()
        for stmt in inputText:
            stmt=stmt.strip()
            if stmt:
                try:
                    val,out=processStatement(stmt)
                    if out: self.outputText.insert(tk.END,out+"\n")
                except Exception as e:
                    self.outputText.insert(tk.END,f"{stmt} = Error: {e}\n")
        self.outputText.config(state=tk.DISABLED)
        updateVarTable(self.varTable)

    def onClear(self):
        self.outputText.config(state=tk.NORMAL)
        self.outputText.delete(1.0,tk.END)
        self.outputText.config(state=tk.DISABLED)

    def onResize(self,event=None):
        self.updateLineNumbers()

# --- Main ---
def main():
    root=tk.Tk()
    root.geometry("1000x600")
    app=ExpressionInterpreter(root)
    root.mainloop()

if __name__=="__main__":
    main()
