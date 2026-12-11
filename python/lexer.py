import re

VALID_CONTAINERS = {"arr", "stk", "que"}
VALID_TYPES = {"i8", "i16", "i32", "f32"}

TOKEN_RULES = [
    ("STRUCT_DEF", r"@[a-zA-Z0-9_:]+"),         # @arr:i16, @stk:i8, @arr:Sensor
    ("PIPE",       r"\|>"),                     # |> (Pipeline operator)
    ("USE",        r"\buse\b"),                 # use "helpers.opti"
    ("READ",       r"\bread\b"),                # read "data.csv" / "archive.zip"
    ("FUNC",       r"\bfn\b"),                  # fn (Function)
    ("STRUCT",     r"\bstruct\b"),              # struct (Lightweight data blueprint)
    ("AS",         r"\bas\b"),                  # as (Explicit narrowing / cast)
    ("LOOP",       r"~"),                       # ~ (Loop)
    ("IF",         r"\?|\bif\b"),               # ? or if
    ("ELSE",       r"\belse\b"),                # else keyword
    ("COLON",      r":"),                       # : (Else shorthand or struct field type)
    ("STRING",     r'"[^"]*"'),                 # "Hello World", "file.txt"
    ("NUMBER",     r"\b\d+(?:\.\d+)?\b"),       # 2, 5, 50, 3.14
    ("COMPARE",    r"==|!=|<=|>=|<|>"),         # >, <, ==, !=
    ("OP",         r"[\+\-\*/]"),               # +, -, *, /
    ("OUTPUT",     r"!"),                       # ! (Print or output)
    ("ASSIGN",     r"="),                       # = (Assignment)
    ("LPAREN",     r"\("),                      # (
    ("RPAREN",     r"\)"),                      # )
    ("LBRACE",     r"\{"),                      # {
    ("RBRACE",     r"\}"),                      # }
    ("LBRACKET",   r"\["),                      # [
    ("RBRACKET",   r"\]"),                      # ]
    ("COMMA",      r","),                       # ,
    ("IDENT",      r"[a-zA-Z_][a-zA-Z0-9_]*"),  # Identifiers (variables, functions, structs)
    ("NEWLINE",    r"\n+"),                     # Line breaks
    ("SKIP",       r"[ \t]+"),                  # Spaces and tabs
    ("MISMATCH",   r"."),                       # Catch-all for invalid characters
]


def format_error(code: str, position: int, message: str) -> str:
    lines = code.split("\n")
    current_pos = 0
    for line in lines:
        if current_pos + len(line) >= position:
            col = position - current_pos
            pointer = " " * col + "^"
            return f"\n  {line}\n  {pointer}\nSyntaxError: {message}"
        current_pos += len(line) + 1
    return f"\nSyntaxError: {message}"


def tokenize(code: str):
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

            is_custom_struct = bool(dtype) and dtype[0].isupper() and dtype.isidentifier()
            if len(parts) > 2 or (dtype not in VALID_TYPES and not is_custom_struct):
                raise SyntaxError(format_error(
                    code, pos,
                    f"Invalid memory type in '{value}'. Expected i8, i16, i32, f32, or a Struct name."
                ))

            value = f"@{container}:{dtype}"

        tokens.append((kind, value))

    return tokens


if __name__ == "__main__":
    sample = """struct Sensor { id: i16, temp: f32 }
fn check(data) {
    @arr:i16 data |> if(>50) { *2 } else { *0 } |> !
}"""
    print(tokenize(sample))