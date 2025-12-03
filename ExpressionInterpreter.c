#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <math.h>
#include <windows.h>

#define MAX_VARS 64
#define MAX_FUNC 8

typedef struct {
    char name[32];
    double value;
} Variable;

Variable vars[MAX_VARS];
int varCount = 0;

// --- Variable Functions ---
double getVar(const char *name, int *found) {
    for(int i = 0; i < varCount; i++)
        if(strcmp(vars[i].name, name) == 0) {
            if(found) *found=1;
            return vars[i].value;
        }
    if(found) *found=0;
    return 0;
}

void setVar(const char *name, double val) {
    for(int i = 0; i < varCount; i++)
        if(strcmp(vars[i].name, name) == 0) {
            vars[i].value = val;
            return;
        }
    if(varCount < MAX_VARS) {
        strcpy(vars[varCount].name, name);
        vars[varCount].value = val;
        varCount++;
    }
}

// --- Tokenizer ---
typedef enum {TOK_NONE, TOK_NUMBER, TOK_VARIABLE, TOK_OP, TOK_LPAREN, TOK_RPAREN, TOK_END} ExprTokenType;

typedef struct {
    ExprTokenType type;
    char text[32];
    double num;
    char op;
} Token;

typedef struct {
    const char *input;
    int pos;
    Token current;
} Tokenizer;

void nextToken(Tokenizer *tz) {
    while(tz->input[tz->pos] && isspace(tz->input[tz->pos])) tz->pos++;
    if(!tz->input[tz->pos]) { tz->current.type = TOK_END; return; }

    char c = tz->input[tz->pos];
    if(isdigit(c) || c=='.') {
        char buf[32]; int i=0;
        while(isdigit(tz->input[tz->pos]) || tz->input[tz->pos]=='.') buf[i++]=tz->input[tz->pos++];
        buf[i]='\0';
        tz->current.type = TOK_NUMBER;
        tz->current.num = atof(buf);
    } else if(isalpha(c)) {
        char buf[32]; int i=0;
        while(isalnum(tz->input[tz->pos]) || tz->input[tz->pos]=='_') buf[i++]=tz->input[tz->pos++];
        buf[i]='\0';
        tz->current.type = TOK_VARIABLE;
        strcpy(tz->current.text, buf);
    } else if(c=='+'||c=='-'||c=='*'||c=='/'||c==',') {
        tz->current.type = TOK_OP;
        tz->current.op = c;
        tz->pos++;
    } else if(c=='(') { tz->current.type=TOK_LPAREN; tz->pos++; }
    else if(c==')') { tz->current.type=TOK_RPAREN; tz->pos++; }
    else { tz->current.type = TOK_NONE; tz->pos++; }
}

// --- Parser/Evaluator (recursive descent) ---
double parseExpression(Tokenizer *tz); // forward

double parseFactor(Tokenizer *tz) {
    double val=0;
    if(tz->current.type==TOK_NUMBER) {
        val = tz->current.num;
        nextToken(tz);
    } else if(tz->current.type==TOK_VARIABLE) {
        int found;
        // Handle math functions: sin, cos, tan, cotan, cosin, square, power
        if(strcmp(tz->current.text,"sin")==0 || strcmp(tz->current.text,"cos")==0 ||
           strcmp(tz->current.text,"tan")==0 || strcmp(tz->current.text,"cotan")==0 ||
           strcmp(tz->current.text,"cosin")==0 || strcmp(tz->current.text,"square")==0 ||
           strcmp(tz->current.text,"power")==0) {
            char func[16]; strcpy(func,tz->current.text);
            nextToken(tz);
            // Skip whitespace and get argument(s)
            double arg1 = parseExpression(tz);
            double arg2=0;
            // For power, get second argument (space-separated)
            if(strcmp(func,"power")==0) {
                arg2 = parseExpression(tz);
            }
            if(strcmp(func,"sin")==0) val = sin(arg1);
            else if(strcmp(func,"cos")==0) val = cos(arg1);
            else if(strcmp(func,"tan")==0) val = tan(arg1);
            else if(strcmp(func,"cotan")==0) {
                double tanVal = tan(arg1);
                if(tanVal != 0) val = 1.0 / tanVal;
                else MessageBox(NULL,"Division by zero in cotan!","Error",MB_OK);
            }
            else if(strcmp(func,"cosin")==0) val = cos(arg1); // Assuming cosin means cosine
            else if(strcmp(func,"square")==0) val = arg1 * arg1;
            else if(strcmp(func,"power")==0) val = pow(arg1,arg2);
        } else if(strcmp(tz->current.text,"show")==0) {
            nextToken(tz);
            // Skip whitespace and get expression to show
            val = parseExpression(tz);
            char buf[128]; snprintf(buf,sizeof(buf),"%g\n",val);
            MessageBox(NULL,buf,"Show",MB_OK);
        } else {
            val = getVar(tz->current.text,&found);
            if(!found) MessageBox(NULL,"Undefined variable!","Error",MB_OK);
            nextToken(tz);
        }
    } else if(tz->current.type==TOK_LPAREN) {
        nextToken(tz);
        val = parseExpression(tz);
        if(tz->current.type==TOK_RPAREN) nextToken(tz);
    }
    return val;
}

double parseTerm(Tokenizer *tz) {
    double val=parseFactor(tz);
    while(tz->current.type==TOK_OP&&(tz->current.op=='*'||tz->current.op=='/')) {
        char op=tz->current.op; nextToken(tz);
        double rhs=parseFactor(tz);
        if(op=='*') val*=rhs;
        else { if(rhs!=0) val/=rhs; else MessageBox(NULL,"Division by zero!","Error",MB_OK); }
    }
    return val;
}

double parseExpression(Tokenizer *tz) {
    double val=parseTerm(tz);
    while(tz->current.type==TOK_OP&&(tz->current.op=='+'||tz->current.op=='-')) {
        char op=tz->current.op; nextToken(tz);
        double rhs=parseTerm(tz);
        if(op=='+') val+=rhs;
        else val-=rhs;
    }
    return val;
}

// --- Strip comments from statement ---
void stripComments(char *stmt) {
    char *p = strchr(stmt, '#');
    if(p) *p = '\0'; // Remove # and everything after
    // Trim trailing whitespace
    p = stmt + strlen(stmt) - 1;
    while(p >= stmt && isspace(*p)) { *p = '\0'; p--; }
}

// --- Process a statement ---
double processStatement(const char *stmt, char *outputLine) {
    char stmtCopy[4096];
    strncpy(stmtCopy, stmt, sizeof(stmtCopy)-1);
    stmtCopy[sizeof(stmtCopy)-1] = '\0';
    
    // Strip comments
    stripComments(stmtCopy);
    
    // Skip if empty after comment removal
    char *p = stmtCopy;
    while(*p && isspace(*p)) p++;
    if(*p == '\0') {
        if(outputLine) outputLine[0] = '\0';
        return 0;
    }
    
    char varName[32];
    double val;
    if(sscanf(stmtCopy," %31[^=]= %lf",varName,&val)==2) {
        p=varName; while(isspace(*p)) p++;
        strcpy(varName,p);
        p=varName+strlen(varName)-1; while(p>=varName && isspace(*p)) {*p='\0'; p--;}
        setVar(varName,val);
        // Don't output assignments - they only update the variable table
        if(outputLine) outputLine[0] = '\0';
        return val;
    } else {
        Tokenizer tz; tz.input=stmtCopy; tz.pos=0; nextToken(&tz);
        double result = parseExpression(&tz);
        // Only output arithmetic expressions
        if(outputLine) snprintf(outputLine,256,"%s = %g",stmtCopy,result);
        return result;
    }
}

// --- Update variable table ---
void updateVarTable(HWND hVarTable) {
    char buf[4096]="";
    for(int i=0;i<varCount;i++) {
        char line[128]; snprintf(line,sizeof(line),"'%s' = %g\r\n", vars[i].name, vars[i].value);
        strncat(buf,line,sizeof(buf)-strlen(buf)-1);
    }
    SetWindowText(hVarTable,buf);
}

// --- Update line numbers ---
void updateLineNumbers(HWND hLineNumbers, HWND hInput) {
    char inputText[4096];
    GetWindowText(hInput, inputText, sizeof(inputText));
    
    int lineCount = 1;
    char *p = inputText;
    while(*p) {
        if(*p == '\r' && *(p+1) == '\n') {
            lineCount++;
            p += 2;
        } else if(*p == '\n') {
            lineCount++;
            p++;
        } else {
            p++;
        }
    }
    
    char lineNumBuf[8192] = "";
    for(int i = 1; i <= lineCount; i++) {
        char line[32];
        snprintf(line, sizeof(line), "%d\r\n", i);
        strncat(lineNumBuf, line, sizeof(lineNumBuf) - strlen(lineNumBuf) - 1);
    }
    
    SetWindowText(hLineNumbers, lineNumBuf);
}

// --- Windows GUI ---
LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam) {
    static char inputBuffer[4096], outputBuffer[8192];
    static HBRUSH hBgBrush = NULL, hEditBrush = NULL, hStaticBrush = NULL, hBtnBrush = NULL;
    static HFONT hFont = NULL, hLabelFont = NULL;
    
    switch(msg) {
        case WM_CREATE: {
            // VS Code dark theme colors
            COLORREF bgColor = RGB(30, 30, 30);      // #1e1e1e
            COLORREF editBgColor = RGB(30, 30, 30);  // #1e1e1e
            COLORREF textColor = RGB(212, 212, 212); // #d4d4d4
            COLORREF labelColor = RGB(156, 220, 254); // #9cdcfe (VS Code blue)
            
            // Create brushes
            hBgBrush = CreateSolidBrush(bgColor);
            hEditBrush = CreateSolidBrush(editBgColor);
            hStaticBrush = CreateSolidBrush(bgColor);
            hBtnBrush = CreateSolidBrush(RGB(45, 45, 45));
            
            // Create monospace font for code editor
            hFont = CreateFont(
                -14, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE,
                ANSI_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                CLEARTYPE_QUALITY, FIXED_PITCH | FF_MODERN, "Consolas"
            );
            
            // Create font for labels
            hLabelFont = CreateFont(
                -12, 0, 0, 0, FW_SEMIBOLD, FALSE, FALSE, FALSE,
                ANSI_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_DONTCARE, "Segoe UI"
            );
            
            // Create labels with better styling
            HWND hLabelInput = CreateWindow("STATIC","Input",WS_CHILD|WS_VISIBLE,10,10,100,20,hwnd,(HMENU)10,NULL,NULL);
            SendMessage(hLabelInput, WM_SETFONT, (WPARAM)hLabelFont, TRUE);
            
            // Create line number control
            HWND hLineNumbers = CreateWindowEx(WS_EX_CLIENTEDGE,"EDIT","1",WS_CHILD|WS_VISIBLE|ES_MULTILINE|ES_READONLY|ES_RIGHT,
                10,30,50,120,hwnd,(HMENU)6,NULL,NULL);
            SendMessage(hLineNumbers, WM_SETFONT, (WPARAM)hFont, TRUE);
            
            // Create input box (moved right to make room for line numbers)
            HWND hInput = CreateWindowEx(WS_EX_CLIENTEDGE,"EDIT","",WS_CHILD|WS_VISIBLE|ES_MULTILINE|ES_AUTOVSCROLL|ES_WANTRETURN,
                60,30,350,120,hwnd,(HMENU)1,NULL,NULL);
            SendMessage(hInput, WM_SETFONT, (WPARAM)hFont, TRUE);
            
            // Initialize line numbers
            updateLineNumbers(hLineNumbers, hInput);
            
            HWND hLabelOutput = CreateWindow("STATIC","Output",WS_CHILD|WS_VISIBLE,10,160,100,20,hwnd,(HMENU)11,NULL,NULL);
            SendMessage(hLabelOutput, WM_SETFONT, (WPARAM)hLabelFont, TRUE);
            
            HWND hOutput = CreateWindowEx(WS_EX_CLIENTEDGE,"EDIT","",WS_CHILD|WS_VISIBLE|ES_MULTILINE|ES_READONLY|ES_AUTOVSCROLL,
                10,180,440,120,hwnd,(HMENU)2,NULL,NULL);
            SendMessage(hOutput, WM_SETFONT, (WPARAM)hFont, TRUE);
            
            HWND hLabelVars = CreateWindow("STATIC","Variables",WS_CHILD|WS_VISIBLE,10,310,100,20,hwnd,(HMENU)12,NULL,NULL);
            SendMessage(hLabelVars, WM_SETFONT, (WPARAM)hLabelFont, TRUE);
            
            HWND hVarTable = CreateWindowEx(WS_EX_CLIENTEDGE,"EDIT","",WS_CHILD|WS_VISIBLE|ES_MULTILINE|ES_READONLY|ES_AUTOVSCROLL,
                10,330,440,90,hwnd,(HMENU)4,NULL,NULL);
            SendMessage(hVarTable, WM_SETFONT, (WPARAM)hFont, TRUE);
            
            // Create buttons with better styling (adjusted for narrower input box)
            HWND hRunBtn = CreateWindow("BUTTON","Run",WS_CHILD|WS_VISIBLE|BS_PUSHBUTTON,
                420,30,80,32,hwnd,(HMENU)3,NULL,NULL);
            SendMessage(hRunBtn, WM_SETFONT, (WPARAM)hLabelFont, TRUE);
            
            HWND hClearBtn = CreateWindow("BUTTON","Clear Output",WS_CHILD|WS_VISIBLE|BS_PUSHBUTTON,
                420,70,80,32,hwnd,(HMENU)5,NULL,NULL);
            SendMessage(hClearBtn, WM_SETFONT, (WPARAM)hLabelFont, TRUE);
            break;
        }
        
        case WM_CTLCOLOREDIT:
        case WM_CTLCOLORSTATIC: {
            HDC hdc = (HDC)wParam;
            HWND hCtrl = (HWND)lParam;
            int id = GetDlgCtrlID(hCtrl);
            
            // Set text color for labels
            if(id == 10 || id == 11 || id == 12) {
                SetTextColor(hdc, RGB(156, 220, 254)); // VS Code blue
                SetBkColor(hdc, RGB(30, 30, 30));
                return (LRESULT)hStaticBrush;
            }
            
            // Set colors for edit controls
            if(id == 1 || id == 2 || id == 4 || id == 6) {
                // Line numbers (id 6) get slightly different color
                if(id == 6) {
                    SetTextColor(hdc, RGB(128, 128, 128)); // Gray for line numbers
                } else {
                    SetTextColor(hdc, RGB(212, 212, 212)); // Light gray text
                }
                SetBkColor(hdc, RGB(30, 30, 30));
                return (LRESULT)hEditBrush;
            }
            
            return DefWindowProc(hwnd, msg, wParam, lParam);
        }
        
        case WM_CTLCOLORBTN: {
            HDC hdc = (HDC)wParam;
            SetTextColor(hdc, RGB(212, 212, 212));
            SetBkColor(hdc, RGB(45, 45, 45));
            return (LRESULT)hBtnBrush;
        }
        
        case WM_VSCROLL: {
            // Synchronize line number scrolling with input box
            HWND hInput = GetDlgItem(hwnd, 1);
            HWND hLineNumbers = GetDlgItem(hwnd, 6);
            if(hInput && hLineNumbers) {
                int scrollPos = SendMessage(hInput, EM_GETFIRSTVISIBLELINE, 0, 0);
                SendMessage(hLineNumbers, EM_LINESCROLL, 0, scrollPos - SendMessage(hLineNumbers, EM_GETFIRSTVISIBLELINE, 0, 0));
            }
            return DefWindowProc(hwnd, msg, wParam, lParam);
        }
        
        case WM_MOUSEWHEEL: {
            // Handle mouse wheel scrolling
            HWND hInput = GetDlgItem(hwnd, 1);
            if(hInput && (HWND)wParam == hInput) {
                HWND hLineNumbers = GetDlgItem(hwnd, 6);
                if(hLineNumbers) {
                    int scrollPos = SendMessage(hInput, EM_GETFIRSTVISIBLELINE, 0, 0);
                    SendMessage(hLineNumbers, EM_LINESCROLL, 0, scrollPos - SendMessage(hLineNumbers, EM_GETFIRSTVISIBLELINE, 0, 0));
                }
            }
            return DefWindowProc(hwnd, msg, wParam, lParam);
        }
        
        case WM_ERASEBKGND: {
            RECT rect;
            GetClientRect(hwnd, &rect);
            FillRect((HDC)wParam, &rect, hBgBrush);
            return 1;
        }
        
        case WM_DESTROY: {
            if(hFont) DeleteObject(hFont);
            if(hLabelFont) DeleteObject(hLabelFont);
            if(hBgBrush) DeleteObject(hBgBrush);
            if(hEditBrush) DeleteObject(hEditBrush);
            if(hStaticBrush) DeleteObject(hStaticBrush);
            if(hBtnBrush) DeleteObject(hBtnBrush);
            PostQuitMessage(0);
            break;
        }
        case WM_COMMAND:
            // Handle text changes in input box to update line numbers
            if(LOWORD(wParam)==1 && HIWORD(wParam)==EN_CHANGE) {
                HWND hInput = GetDlgItem(hwnd, 1);
                HWND hLineNumbers = GetDlgItem(hwnd, 6);
                if(hInput && hLineNumbers) {
                    // Synchronize scrolling
                    int scrollPos = SendMessage(hInput, EM_GETFIRSTVISIBLELINE, 0, 0);
                    SendMessage(hLineNumbers, EM_LINESCROLL, 0, scrollPos);
                    
                    // Update line numbers
                    updateLineNumbers(hLineNumbers, hInput);
                }
            }
            if(LOWORD(wParam)==3) { // Run
                // Clear output text box immediately
                HWND hOutput=GetDlgItem(hwnd,2);
                outputBuffer[0]='\0';
                SetWindowText(hOutput,outputBuffer);
                
                HWND hInput=GetDlgItem(hwnd,1); GetWindowText(hInput,inputBuffer,sizeof(inputBuffer));
                char inputCopy[4096]; strncpy(inputCopy,inputBuffer,sizeof(inputCopy)); inputCopy[sizeof(inputCopy)-1]='\0';
                char *stmt=strtok(inputCopy,"\r\n");
                while(stmt) {
                    while(*stmt && isspace(*stmt)) stmt++;
                    // Skip empty lines and lines starting with #
                    if(*stmt=='\0' || *stmt=='#') { stmt=strtok(NULL,"\r\n"); continue; }
                    char line[256];
                    processStatement(stmt,line);
                    // Only add to output if line is not empty (after comment stripping)
                    if(line[0] != '\0') {
                        strncat(outputBuffer,line,sizeof(outputBuffer)-strlen(outputBuffer)-1);
                        strncat(outputBuffer,"\r\n",sizeof(outputBuffer)-strlen(outputBuffer)-1);
                    }
                    stmt=strtok(NULL,"\r\n");
                }
                SetWindowText(hOutput,outputBuffer);
                HWND hVarTable=GetDlgItem(hwnd,4); updateVarTable(hVarTable);
            }
            if(LOWORD(wParam)==5) { // Clear Output
                HWND hOutput=GetDlgItem(hwnd,2); outputBuffer[0]='\0'; SetWindowText(hOutput,outputBuffer);
            }
            break;
    }
    return DefWindowProc(hwnd,msg,wParam,lParam);
}

int WINAPI WinMain(HINSTANCE hInstance,HINSTANCE hPrevInstance,LPSTR lpCmdLine,int nCmdShow){
    WNDCLASS wc={0};
    wc.lpfnWndProc=WndProc;
    wc.hInstance=hInstance;
    wc.lpszClassName="MiniLang";
    wc.hbrBackground=(HBRUSH)(COLOR_WINDOW+1); // Will be overridden by WM_ERASEBKGND
    RegisterClass(&wc);
    HWND hwnd=CreateWindow("MiniLang","Miniature Programming Language",WS_OVERLAPPEDWINDOW,100,100,500,450,NULL,NULL,hInstance,NULL);
    ShowWindow(hwnd,nCmdShow);
    MSG msg; while(GetMessage(&msg,NULL,0,0)){ TranslateMessage(&msg); DispatchMessage(&msg);}
    return 0;
}
