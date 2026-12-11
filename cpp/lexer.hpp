#ifndef LEXER_HPP
#define LEXER_HPP

#include <string>
#include <string_view>
#include <vector>

enum class TokenType {
    STRUCT_DEF,   // @arr:i16, @stk:i8, @arr:Sensor
    PIPE,         // |>
    USE,          // use "helpers.opti"
    READ,         // read "data.csv" / "doc.pdf" / "files.zip"
    FUNC,         // fn
    STRUCT,       // struct
    CAST,         // as (Explicit type narrowing, e.g., as i8)
    CLAMP,        // clamp (Explicit range clamping)
    LOOP,         // ~
    IF,           // ? or if
    ELSE,         // : or else
    STRING,       // "Hello World"
    NUMBER,       // 2, 5, 50, 3.14
    COMPARE,      // ==, !=, <=, >=, <, >
    OP,           // +, -, *, /
    OUTPUT,       // !
    ASSIGN,       // =
    COLON_TYPE,   // :
    LPAREN,       // (
    RPAREN,       // )
    LBRACE,       // {
    RBRACE,       // }
    LBRACKET,     // [
    RBRACKET,     // ]
    COMMA,        // ,
    IDENT,        // Variable, function, & struct names
    NEWLINE,      // \n
    END_OF_FILE
};

struct Token {
    TokenType type;
    std::string value;
    int line;
};

class Lexer {
private:
    std::string_view source;
    size_t cursor = 0;
    int line = 1;

    char peek() const;
    char peekNext() const;
    char advance();
    
    [[noreturn]] void throwSyntaxError(size_t errorPos, const std::string& message) const;

    Token readStructDef();
    Token readIdentifierOrKeyword();
    Token readString();
    Token readNumber();

public:
    explicit Lexer(std::string_view src) : source(src) {}
    std::vector<Token> tokenize();
};

#endif