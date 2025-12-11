#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_VARS 64

typedef struct {
  char name[32];
  double value;
} Variable;

Variable vars[MAX_VARS];
int varCount = 0;

// --- Variable Functions ---
double getVar(const char *name, int *found) {
  for (int i = 0; i < varCount; i++)
    if (strcmp(vars[i].name, name) == 0) {
      if (found)
        *found = 1;
      return vars[i].value;
    }
  if (found)
    *found = 0;
  return 0;
}

void setVar(const char *name, double val) {
  for (int i = 0; i < varCount; i++)
    if (strcmp(vars[i].name, name) == 0) {
      vars[i].value = val;
      return;
    }
  if (varCount < MAX_VARS) {
    strcpy(vars[varCount].name, name);
    vars[varCount].value = val;
    varCount++;
  }
}

// --- Tokenizer ---
typedef enum {
  TOK_NONE,
  TOK_NUMBER,
  TOK_VARIABLE,
  TOK_LPAREN,
  TOK_RPAREN,
  TOK_END,
  // Operators
  TOK_PLUS,  // +
  TOK_MINUS, // -
  TOK_MUL,   // *
  TOK_DIV,   // /
  TOK_MOD,   // %
  TOK_POW,   // ^
  TOK_EQ,    // ==
  TOK_NE,    // !=
  TOK_LT,    // <
  TOK_GT,    // >
  TOK_LE,    // <=
  TOK_GE,    // >=
  TOK_AND,   // and
  TOK_OR,    // or
  TOK_NOT,   // not
  TOK_ASSIGN // =
} ExprTokenType;

typedef struct {
  ExprTokenType type;
  char text[32];
  double num;
} Token;

typedef struct {
  const char *input;
  int pos;
  Token current;
} Tokenizer;

void nextToken(Tokenizer *tz) {
  while (tz->input[tz->pos] && isspace(tz->input[tz->pos]))
    tz->pos++;

  if (!tz->input[tz->pos]) {
    tz->current.type = TOK_END;
    return;
  }

  char c = tz->input[tz->pos];

  // Numbers
  if (isdigit(c) || c == '.') {
    char buf[32];
    int i = 0;
    while ((isdigit(tz->input[tz->pos]) || tz->input[tz->pos] == '.') && i < 31)
      buf[i++] = tz->input[tz->pos++];
    buf[i] = '\0';
    tz->current.type = TOK_NUMBER;
    tz->current.num = atof(buf);
    return;
  }

  // Identifiers / Keywords
  if (isalpha(c)) {
    char buf[32];
    int i = 0;
    while ((isalnum(tz->input[tz->pos]) || tz->input[tz->pos] == '_') && i < 31)
      buf[i++] = tz->input[tz->pos++];
    buf[i] = '\0';
    strcpy(tz->current.text, buf);

    // Keywords check
    if (strcmp(buf, "and") == 0)
      tz->current.type = TOK_AND;
    else if (strcmp(buf, "or") == 0)
      tz->current.type = TOK_OR;
    else if (strcmp(buf, "not") == 0)
      tz->current.type = TOK_NOT;
    else
      tz->current.type = TOK_VARIABLE;
    return;
  }

  // Multi-char operators
  char next = tz->input[tz->pos + 1];
  if (c == '=' && next == '=') {
    tz->current.type = TOK_EQ;
    tz->pos += 2;
    return;
  }
  if (c == '!' && next == '=') {
    tz->current.type = TOK_NE;
    tz->pos += 2;
    return;
  }
  if (c == '<' && next == '=') {
    tz->current.type = TOK_LE;
    tz->pos += 2;
    return;
  }
  if (c == '>' && next == '=') {
    tz->current.type = TOK_GE;
    tz->pos += 2;
    return;
  }

  // Single-char operators
  switch (c) {
  case '+':
    tz->current.type = TOK_PLUS;
    break;
  case '-':
    tz->current.type = TOK_MINUS;
    break;
  case '*':
    tz->current.type = TOK_MUL;
    break;
  case '/':
    tz->current.type = TOK_DIV;
    break;
  case '%':
    tz->current.type = TOK_MOD;
    break;
  case '^':
    tz->current.type = TOK_POW;
    break;
  case '(':
    tz->current.type = TOK_LPAREN;
    break;
  case ')':
    tz->current.type = TOK_RPAREN;
    break;
  case '<':
    tz->current.type = TOK_LT;
    break;
  case '>':
    tz->current.type = TOK_GT;
    break;
  case '=':
    tz->current.type = TOK_ASSIGN;
    break;
  case '!':
    tz->current.type = TOK_NOT;
    break; // Accept ! as NOT alias?
  default:
    tz->current.type = TOK_NONE;
    break;
  }
  tz->pos++;
}

// --- Parser (Recursive Descent) ---
double parseLogicOr(Tokenizer *tz);

double parseFactor(Tokenizer *tz) {
  double val = 0;
  if (tz->current.type == TOK_NUMBER) {
    val = tz->current.num;
    nextToken(tz);
  } else if (tz->current.type == TOK_VARIABLE) {
    // Handle Constants
    if (strcmp(tz->current.text, "PI") == 0)
      val = 3.14159265358979323846;
    else if (strcmp(tz->current.text, "E") == 0)
      val = 2.71828182845904523536;
    // Check for Math Functions
    else if (strcmp(tz->current.text, "sin") == 0 ||
             strcmp(tz->current.text, "cos") == 0 ||
             strcmp(tz->current.text, "cosin") == 0 ||
             strcmp(tz->current.text, "tan") == 0 ||
             strcmp(tz->current.text, "cotan") == 0 ||
             strcmp(tz->current.text, "square") == 0 ||
             strcmp(tz->current.text, "sqrt") == 0 ||
             strcmp(tz->current.text, "power") == 0 ||
             strcmp(tz->current.text, "show") == 0) {

      char func[32];
      strcpy(func, tz->current.text);
      nextToken(tz);

      if (strcmp(func, "show") == 0) {
        val = parseLogicOr(tz); // allows showing any expression
        printf("SHOW: %g\n", val);
        return val;
      }

      double arg = parseLogicOr(tz); // First argument

      double arg2 = 0;
      if (strcmp(func, "power") == 0) {
        arg2 = parseLogicOr(tz); // Second argument for power
      }

      if (strcmp(func, "sin") == 0)
        val = sin(arg);
      else if (strcmp(func, "cos") == 0 || strcmp(func, "cosin") == 0)
        val = cos(arg);
      else if (strcmp(func, "tan") == 0)
        val = tan(arg);
      else if (strcmp(func, "cotan") == 0) {
        if (tan(arg) != 0)
          val = 1.0 / tan(arg);
        else
          fprintf(stderr, "Error: Div by zero in cotan\n");
      } else if (strcmp(func, "square") == 0)
        val = arg * arg;
      else if (strcmp(func, "sqrt") == 0) {
        if (arg >= 0)
          val = sqrt(arg);
        else
          fprintf(stderr, "Error: Negative sqrt\n");
      } else if (strcmp(func, "power") == 0) {
        val = pow(arg, arg2);
      }
    } else {
      // Variable lookup
      int found;
      val = getVar(tz->current.text, &found);
      if (!found)
        fprintf(stderr, "Error: Undefined variable '%s'!\n", tz->current.text);
      nextToken(tz);
    }
  } else if (tz->current.type == TOK_LPAREN) {
    nextToken(tz);
    val = parseLogicOr(tz); // Reset recursion to top level
    if (tz->current.type == TOK_RPAREN)
      nextToken(tz);
    else
      fprintf(stderr, "Error: Expected ')'\n");
  } else if (tz->current.type == TOK_PLUS) { // Unary +
    nextToken(tz);
    return parseFactor(tz);
  } else if (tz->current.type == TOK_MINUS) { // Unary -
    nextToken(tz);
    return -parseFactor(tz);
  } else if (tz->current.type == TOK_NOT) { // Unary Not
    nextToken(tz);
    return !((int)parseFactor(tz));
  }
  return val;
}

double parsePower(Tokenizer *tz) {
  double val = parseFactor(tz);
  while (tz->current.type == TOK_POW) {
    nextToken(tz);
    double rhs = parseFactor(tz); // Right associative commonly, but here left
                                  // is simpler for now, usually power is Right
    // To make it right associative: double rhs = parsePower(tz);
    // Let's stick to simple Left for consistency unless required.
    val = pow(val, rhs);
  }
  return val;
}

double parseMulDiv(Tokenizer *tz) {
  double val = parsePower(tz);
  while (tz->current.type == TOK_MUL || tz->current.type == TOK_DIV ||
         tz->current.type == TOK_MOD) {
    ExprTokenType op = tz->current.type;
    nextToken(tz);
    double rhs = parsePower(tz);
    if (op == TOK_MUL)
      val *= rhs;
    else if (op == TOK_DIV) {
      if (rhs != 0)
        val /= rhs;
      else
        fprintf(stderr, "Error: Division by zero\n");
    } else if (op == TOK_MOD) {
      if (rhs != 0)
        val = fmod(val, rhs);
      else
        fprintf(stderr, "Error: Modulo by zero\n");
    }
  }
  return val;
}

double parseAddSub(Tokenizer *tz) {
  double val = parseMulDiv(tz);
  while (tz->current.type == TOK_PLUS || tz->current.type == TOK_MINUS) {
    ExprTokenType op = tz->current.type;
    nextToken(tz);
    double rhs = parseMulDiv(tz);
    if (op == TOK_PLUS)
      val += rhs;
    else
      val -= rhs;
  }
  return val;
}

double parseRelational(Tokenizer *tz) {
  double val = parseAddSub(tz);
  while (tz->current.type == TOK_LT || tz->current.type == TOK_LE ||
         tz->current.type == TOK_GT || tz->current.type == TOK_GE) {
    ExprTokenType op = tz->current.type;
    nextToken(tz);
    double rhs = parseAddSub(tz);
    if (op == TOK_LT)
      val = (val < rhs);
    else if (op == TOK_LE)
      val = (val <= rhs);
    else if (op == TOK_GT)
      val = (val > rhs);
    else if (op == TOK_GE)
      val = (val >= rhs);
  }
  return val;
}

double parseEquality(Tokenizer *tz) {
  double val = parseRelational(tz);
  while (tz->current.type == TOK_EQ || tz->current.type == TOK_NE) {
    ExprTokenType op = tz->current.type;
    nextToken(tz);
    double rhs = parseRelational(tz);
    if (op == TOK_EQ)
      val = (val == rhs);
    else if (op == TOK_NE)
      val = (val != rhs);
  }
  return val;
}

double parseLogicAnd(Tokenizer *tz) {
  double val = parseEquality(tz);
  while (tz->current.type == TOK_AND) {
    nextToken(tz);
    double rhs = parseEquality(tz);
    val = (val && rhs);
  }
  return val;
}

double parseLogicOr(Tokenizer *tz) {
  double val = parseLogicAnd(tz);
  while (tz->current.type == TOK_OR) {
    nextToken(tz);
    double rhs = parseLogicAnd(tz);
    val = (val || rhs);
  }
  return val;
}

// Entry point
double parseExpression(Tokenizer *tz) { return parseLogicOr(tz); }

// --- Strip comments from statement ---
void stripComments(char *stmt) {
  char *p = strchr(stmt, '#');
  if (p)
    *p = '\0'; // Remove # and everything after
  // Trim trailing whitespace
  if (strlen(stmt) > 0) {
    p = stmt + strlen(stmt) - 1;
    while (p >= stmt && isspace(*p)) {
      *p = '\0';
      p--;
    }
  }
}

// --- Process a statement ---
void processStatement(const char *stmt) {
  char stmtCopy[4096];
  strncpy(stmtCopy, stmt, sizeof(stmtCopy) - 1);
  stmtCopy[sizeof(stmtCopy) - 1] = '\0';

  // Strip comments
  stripComments(stmtCopy);

  // Skip if empty after comment removal
  char *p = stmtCopy;
  while (*p && isspace(*p))
    p++;
  if (*p == '\0') {
    return;
  }

  char varName[32];
  double val;
  // Check for assignment: var = val or var = expression
  // We must find a '=' that is NOT part of '==', '!=', '<=', '>='
  char *eq = NULL;
  char *p_scan = stmtCopy;
  while (*p_scan) {
    if (*p_scan == '=') {
      // Check context
      int is_relational = 0;
      if (p_scan > stmtCopy) {
        char prev = *(p_scan - 1);
        if (prev == '<' || prev == '>' || prev == '!' || prev == '=')
          is_relational = 1;
      }
      if (*(p_scan + 1) == '=')
        is_relational = 1;

      if (!is_relational) {
        eq = p_scan;
        break;
      }
    }
    p_scan++;
  }

  if (eq) {
    *eq = '\0'; // split string
    char *v = stmtCopy;
    while (*v && isspace(*v))
      v++;
    strcpy(varName, v);
    // Trim trailing space on varName
    char *end = varName + strlen(varName) - 1;
    while (end >= varName && isspace(*end)) {
      *end = '\0';
      end--;
    }

    // Parse RHS
    Tokenizer tz;
    tz.input = eq + 1;
    tz.pos = 0;
    nextToken(&tz);
    val = parseExpression(&tz);
    setVar(varName, val);
    printf("%s = %g\n", varName, val);
  } else {
    Tokenizer tz;
    tz.input = stmtCopy;
    tz.pos = 0;
    nextToken(&tz);
    double result = parseExpression(&tz);
    printf("%g\n", result);
  }
}

int main() {
  printf("MiniLang Interpreter (CLI Version)\n");
  printf("Type 'exit' or 'quit' to close.\n");

  char buffer[4096];
  while (1) {
    printf("> ");
    if (!fgets(buffer, sizeof(buffer), stdin))
      break;

    // Remove newline
    buffer[strcspn(buffer, "\n")] = 0;

    if (strcmp(buffer, "exit") == 0 || strcmp(buffer, "quit") == 0)
      break;

    if (strcmp(buffer, "dump_vars") == 0) {
      for (int i = 0; i < varCount; i++)
        printf("__VAR|%s|%f\n", vars[i].name, vars[i].value);
      continue;
    }

    processStatement(buffer);
    fflush(stdout);
  }
  return 0;
}
