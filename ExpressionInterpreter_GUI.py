import tkinter as tk
from tkinter import messagebox, scrolledtext
import subprocess
import os
import re

# --- GUI Application ---
class ExpressionInterpreter:
    def __init__(self, root):
        self.root = root
        self.root.title("MiniLang Interpreter (Mac/C Back-end)")
        self.root.geometry("500x480")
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
        
        # Path to C executable
        self.exec_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ExpressionInterpreter_Mac")
        if not os.path.exists(self.exec_path):
            messagebox.showerror("Error", f"Executable not found at:\n{self.exec_path}\nPlease compile it first using clang.")

    def createWidgets(self):
        # Fonts
        self.codeFont = ("Menlo", 12) # Menlo is better on Mac
        self.labelFont = ("Segoe UI", 11, "bold") # Fallback to sans-serif
        
        # Input section
        self.labelInput = tk.Label(self.root, text="Input Code", bg=self.bgColor, fg=self.labelColor, font=self.labelFont)
        self.labelInput.place(x=10, y=10, width=100, height=20)
        
        # Line numbers
        self.lineNumbers = tk.Text(self.root, wrap=tk.NONE, state=tk.DISABLED, bg=self.bgColor, 
                                   fg=self.lineNumColor, font=self.codeFont, width=3, relief=tk.FLAT,
                                   borderwidth=1, highlightthickness=0)
        self.lineNumbers.place(x=10, y=35, height=140)
        
        # Input text box
        self.inputText = tk.Text(self.root, wrap=tk.WORD, bg=self.bgColor, fg=self.textColor, 
                                 font=self.codeFont, relief=tk.FLAT, borderwidth=1, 
                                 highlightthickness=1, highlightbackground="#3e3e3e", insertbackground=self.textColor)
        self.inputText.place(x=45, y=35, width=440, height=140)
        self.inputText.bind('<KeyRelease>', self.onInputChange)
        self.inputText.bind('<Button-1>', self.onInputChange)
        self.inputText.bind('<MouseWheel>', self.syncScroll)
        
        # Output section
        self.labelOutput = tk.Label(self.root, text="Output", bg=self.bgColor, fg=self.labelColor, font=self.labelFont)
        self.labelOutput.place(x=10, y=185, width=100, height=20)
        
        self.outputText = tk.Text(self.root, wrap=tk.WORD, state=tk.DISABLED, bg=self.bgColor, 
                                  fg=self.textColor, font=self.codeFont, relief=tk.FLAT, borderwidth=1,
                                  highlightthickness=1, highlightbackground="#3e3e3e")
        self.outputText.place(x=10, y=210, width=480, height=120)
        
        # Variables section
        self.labelVars = tk.Label(self.root, text="Variable State", bg=self.bgColor, fg=self.labelColor, font=self.labelFont)
        self.labelVars.place(x=10, y=340, width=120, height=20)
        
        self.varTable = tk.Text(self.root, wrap=tk.WORD, state=tk.DISABLED, bg=self.bgColor, 
                                fg=self.textColor, font=self.codeFont, relief=tk.FLAT, borderwidth=1,
                                highlightthickness=1, highlightbackground="#3e3e3e")
        self.varTable.place(x=10, y=365, width=480, height=100)
        
        # Buttons
        self.runButton = tk.Button(self.root, text="▶ Run Code", command=self.onRun, bg=self.btnColor, 
                                  fg=self.textColor, font=self.labelFont, relief=tk.RAISED,
                                  highlightbackground=self.bgColor)
        self.runButton.place(x=380, y=5, width=100, height=25)
        
        # Initialize line numbers
        self.updateLineNumbers()
    
    def updateLineNumbers(self):
        inputText = self.inputText.get(1.0, tk.END)
        lines = inputText.split('\n')
        lineCount = len(lines) if lines[-1] else len(lines) - 1
        if lineCount < 1: lineCount = 1
        
        lineNumText = ""
        for i in range(1, lineCount + 1):
            lineNumText += f"{i}\n"
        
        self.lineNumbers.config(state=tk.NORMAL)
        self.lineNumbers.delete(1.0, tk.END)
        self.lineNumbers.insert(1.0, lineNumText)
        self.lineNumbers.config(state=tk.DISABLED)
    
    def syncScroll(self, event=None):
        try:
            inputFirstLine = self.inputText.index("@0,0").split('.')[0]
            self.lineNumbers.see(f"{inputFirstLine}.0")
        except:
            pass
    
    def onInputChange(self, event=None):
        self.updateLineNumbers()
        self.syncScroll()
        return None
    
    def onRun(self):
        # Clear output
        self.outputText.config(state=tk.NORMAL)
        self.outputText.delete(1.0, tk.END)
        self.outputText.config(state=tk.DISABLED)
        
        # Get input code
        code = self.inputText.get(1.0, tk.END)
        
        # Prepare input for C process: Code + Dump Vars + Exit
        # Note: We append dump_vars then exit to ensure process terminates
        full_input = code + "\ndump_vars\nexit\n"
        
        try:
            # Run C executable
            process = subprocess.Popen(
                [self.exec_path],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            stdout, stderr = process.communicate(input=full_input)
            
            # Process Output
            output_lines = []
            var_lines = []
            
            for line in stdout.splitlines():
                if line.startswith("> "): 
                    line = line[2:] # Remove prompt if it appears echoed
                
                # Filter out the prompts mixed in
                line = line.replace("> ", "")
                
                if line.startswith("__VAR|"):
                    parts = line.split('|')
                    if len(parts) >= 3:
                        var_lines.append(f"{parts[1]} = {parts[2]}")
                elif "MiniLang Interpreter" in line or "Type 'exit'" in line:
                    continue # Skip header
                elif line.strip() == "":
                    continue
                else:
                    output_lines.append(line)
            
            # Update Output Display
            self.outputText.config(state=tk.NORMAL)
            self.outputText.insert(1.0, "\n".join(output_lines))
            self.outputText.config(state=tk.DISABLED)
            
            # Update Variable Table
            self.varTable.config(state=tk.NORMAL)
            self.varTable.delete(1.0, tk.END)
            self.varTable.insert(1.0, "\n".join(var_lines))
            self.varTable.config(state=tk.DISABLED)
            
            if stderr:
                print("Stderr:", stderr)
                
        except Exception as e:
            self.outputText.config(state=tk.NORMAL)
            self.outputText.insert(1.0, f"Error running C backend: {str(e)}")
            self.outputText.config(state=tk.DISABLED)

# --- Main Entry Point ---
def main():
    root = tk.Tk()
    app = ExpressionInterpreter(root)
    root.mainloop()

if __name__ == "__main__":
    main()
