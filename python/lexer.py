import re

VALID_CONTAINERS = {"arr", "stk", "que"}
VALID_TYPES = {"i8", "i16", "i32", "f32"}

TOKEN_RULES = [
    ("STRUCT_DEF", r"@[a-zA-Z0-9_:]+"),         # @arr:i16, @stk:i8, @arr:Sensor
    ("PIPE",       r"\|>"),                     # |> (Conveyor belt pipe)
    ("USE",        r"\buse\b"),                 # use "helpers.opti" (Import .opti files)
    ("READ",       r"\bread\b"),                # read "data.csv" / "doc.pdf" / "files.zip"
    ("FUNC",       r"\bfn\b"),                  # fn (Function)
    ("STRUCT",     r"\bstruct\b"),              # struct (Lightweight data blueprint)
    ("LOOP",       r"~"),                       # ~ (Loop)
    ("IF",         r"\?|\bif\b"),               # ? or if
    ("ELSE",       r":|\belse\b"),              # : or else
    ("STRING",     r'"[^"]*"'),                 # "Hello World", "doc.pdf", "data.zip"
    ("NUMBER",     r"\b\d+(?:\.\d+)?\b"),       # 2, 5, 50, 3.14
    ("COMPARE",    r"==|!=|<=|>=|<|>"),         # >, <, ==, !=
    ("OP",         r"[\+\-\*/]"),               # +, -, *, /
    ("OUTPUT",     r"!"),                       # ! (Print or Return)
    ("ASSIGN",     r"="),                       # = (Assignment)
    ("COLON_TYPE", r":"),                       # : (Used in struct fields like id: i16)
    ("LPAREN",     r"\("),                      # (
    ("RPAREN",     r"\)"),                      # )
    ("LBRACE",     r"\{"),                      # {
    ("RBRACE",     r"\}"),                      # }
    ("LBRACKET",   r"\["),                      # [
    ("RBRACKET",   r"\]"),                      # ]
    ("COMMA",      r","),                       # ,
    ("IDENT",      r"[a-zA-Z_][a-zA-Z0-9_]*"),  # Variable, function, & struct names
    ("NEWLINE",    r"\n+"),                     # Separates lines cleanly
    ("SKIP",       r"[ \t]+"),                  # Ignores spaces and tabs
    ("MISMATCH",   r"."),                       # Catch-all for typos
]

def format_error(code, position, message):
    lines = code.split("\n")
    current_pos = 0
    for line in lines:
        if current_pos + len(line) >= position:
            col = position - current_pos
            pointer = " " * col + "^"
            return f"\n  {line}\n  {pointer}\nSyntaxError: {message}"
        current_pos += len(line) + 1
    return f"\nSyntaxError: {message}"

def tokenize(code):
    tokens = []
    master_pattern = "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_RULES)
    
    for match in re.finditer(master_pattern, code):
        kind = match.lastgroup
        value = match.group()
        pos = match.start()
        
        if kind == "SKIP":
            continue
            
        elif kind == "MISMATCH":
            raise SyntaxError(format_error(code, pos, f"Unknown symbol '{value}'"))
            
        elif kind == "STRUCT_DEF":
            raw_tag = value[1:]
            parts = raw_tag.split(":")
            container = parts[0]
            dtype = parts[1] if len(parts) > 1 else "i32"
            
            if container not in VALID_CONTAINERS:
                raise SyntaxError(format_error(
                    code, pos,
                    f"Invalid container '@{container}'. Expected @arr, @stk, or @que."
                ))
            is_custom_struct = dtype[0].isupper() if dtype else False
            if (dtype not in VALID_TYPES and not is_custom_struct) or len(parts) > 2:
                raise SyntaxError(format_error(
                    code, pos,
                    f"Invalid memory type in '{value}'. Expected i8, i16, i32, f32, or a Struct name."
                ))
            value = f"@{container}:{dtype}"
                
        tokens.append((kind, value))
        
    return tokens

# --- TEST: .opti Import + File & ZIP Reading ---
sample_code = """use "math_helpers.opti"
read "scores.zip" |> @arr:i16 |> if(>50) { *2 } else { *0 } |> !"""
print(tokenize(sample_code))