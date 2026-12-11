#include "lexer.hpp"
#include <iostream>
#include <fstream>
#include <sstream>
#include <cctype>
#include <stdexcept>
#include <unordered_set>

char Lexer::peek() const {
    return (cursor < source.length()) ? source[cursor] : '\0';
}

char Lexer::peekNext() const {
    return (cursor + 1 < source.length()) ? source[cursor + 1] : '\0';
}

char Lexer::advance() {
    char current = peek();
    if (current == '\n') line++;
    cursor++;
    return current;
}

void Lexer::throwSyntaxError(size_t errorPos, const std::string& message) const {
    size_t lineStart = source.rfind('\n', errorPos == 0 ? 0 : errorPos - 1);
    lineStart = (lineStart == std::string_view::npos) ? 0 : lineStart + 1;

    size_t lineEnd = source.find('\n', errorPos);
    if (lineEnd == std::string_view::npos) lineEnd = source.length();

    std::string_view errorLine = source.substr(lineStart, lineEnd - lineStart);
    size_t col = errorPos - lineStart;
    std::string pointer(col, ' ');
    pointer += '^';

    std::string fullError = "\n  " + std::string(errorLine) + "\n  " + pointer + "\nSyntaxError: " + message;
    throw std::runtime_error(fullError);
}

Token Lexer::readStructDef() {
    size_t startPos = cursor;
    int startLine = line;
    advance(); // Skip '@'

    size_t bodyStart = cursor;
    while (std::isalnum(peek()) || peek() == '_' || peek() == ':') {
        advance();
    }

    std::string_view rawTag = source.substr(bodyStart, cursor - bodyStart);
    
    size_t firstColon = rawTag.find(':');
    size_t secondColon = (firstColon != std::string_view::npos) ? rawTag.find(':', firstColon + 1) : std::string_view::npos;

    std::string container = std::string(rawTag.substr(0, firstColon));
    std::string dtype = (firstColon != std::string_view::npos) 
                        ? std::string(rawTag.substr(firstColon + 1, secondColon - firstColon - 1)) 
                        : "i32";

    static const std::unordered_set<std::string> VALID_CONTAINERS = {"arr", "stk", "que"};
    static const std::unordered_set<std::string> VALID_TYPES = {"i8", "i16", "i32", "f32"};

    if (VALID_CONTAINERS.find(container) == VALID_CONTAINERS.end()) {
        throwSyntaxError(startPos, "Invalid container '@" + container + "'. Expected @arr, @stk, or @que.");
    }

    bool isCustomStruct = !dtype.empty() && std::isupper(static_cast<unsigned char>(dtype[0]));
    if ((VALID_TYPES.find(dtype) == VALID_TYPES.end() && !isCustomStruct) || secondColon != std::string_view::npos) {
        std::string fullVal = "@" + std::string(rawTag);
        throwSyntaxError(startPos, "Invalid memory type in '" + fullVal + "'. Expected i8, i16, i32, f32, or a Struct name.");
    }

    return {TokenType::STRUCT_DEF, "@" + container + ":" + dtype, startLine};
}

Token Lexer::readIdentifierOrKeyword() {
    size_t start = cursor;
    int startLine = line;

    while (std::isalnum(peek()) || peek() == '_') {
        advance();
    }

    std::string text(source.substr(start, cursor - start));
    TokenType type = TokenType::IDENT;

    if (text == "use") type = TokenType::USE;
    else if (text == "read") type = TokenType::READ;
    else if (text == "fn") type = TokenType::FUNC;
    else if (text == "struct") type = TokenType::STRUCT;
    else if (text == "as") type = TokenType::CAST;
    else if (text == "clamp") type = TokenType::CLAMP;
    else if (text == "if") type = TokenType::IF;
    else if (text == "else") type = TokenType::ELSE;

    return {type, text, startLine};
}

Token Lexer::readString() {
    size_t startPos = cursor;
    int startLine = line;
    advance(); // Consume opening '"'

    while (peek() != '"' && peek() != '\0') {
        advance();
    }

    if (peek() == '\0') {
        throwSyntaxError(startPos, "Unterminated string literal.");
    }

    advance(); // Consume closing '"'
    std::string text(source.substr(startPos, cursor - startPos));
    return {TokenType::STRING, text, startLine};
}

Token Lexer::readNumber() {
    size_t start = cursor;
    int startLine = line;

    while (std::isdigit(peek())) {
        advance();
    }

    if (peek() == '.' && std::isdigit(peekNext())) {
        advance();
        while (std::isdigit(peek())) {
            advance();
        }
    }

    return {TokenType::NUMBER, std::string(source.substr(start, cursor - start)), startLine};
}

std::vector<Token> Lexer::tokenize() {
    std::vector<Token> tokens;
    bool insideStructBrace = false;

    while (cursor < source.length()) {
        char c = peek();
        size_t pos = cursor;
        int currentLine = line;

        if (c == ' ' || c == '\t' || c == '\r') {
            advance();
        }
        else if (c == '\n') {
            while (peek() == '\n') {
                advance();
            }
            tokens.push_back({TokenType::NEWLINE, "\\n", currentLine});
        }
        else if (c == '@') {
            tokens.push_back(readStructDef());
        }
        else if (c == '|' && peekNext() == '>') {
            advance(); advance();
            tokens.push_back({TokenType::PIPE, "|>", currentLine});
        }
        else if ((c == '=' || c == '!' || c == '<' || c == '>') && peekNext() == '=') {
            std::string op;
            op += advance();
            op += advance();
            tokens.push_back({TokenType::COMPARE, op, currentLine});
        }
        else if (c == '<' || c == '>') {
            advance();
            tokens.push_back({TokenType::COMPARE, std::string(1, c), currentLine});
        }
        else if (c == '"') {
            tokens.push_back(readString());
        }
        else if (std::isdigit(c)) {
            tokens.push_back(readNumber());
        }
        else if (std::isalpha(c) || c == '_') {
            Token tok = readIdentifierOrKeyword();
            if (tok.type == TokenType::STRUCT) insideStructBrace = true;
            tokens.push_back(tok);
        }
        else {
            advance();
            switch (c) {
                case '~': tokens.push_back({TokenType::LOOP, "~", currentLine}); break;
                case '?': tokens.push_back({TokenType::IF, "?", currentLine}); break;
                case ':': 
                    if (insideStructBrace) {
                        tokens.push_back({TokenType::COLON_TYPE, ":", currentLine});
                    } else {
                        tokens.push_back({TokenType::ELSE, ":", currentLine});
                    }
                    break;
                case '+': case '-': case '*': case '/':
                    tokens.push_back({TokenType::OP, std::string(1, c), currentLine}); break;
                case '!': tokens.push_back({TokenType::OUTPUT, "!", currentLine}); break;
                case '=': tokens.push_back({TokenType::ASSIGN, "=", currentLine}); break;
                case '(': tokens.push_back({TokenType::LPAREN, "(", currentLine}); break;
                case ')': tokens.push_back({TokenType::RPAREN, ")", currentLine}); break;
                case '{': tokens.push_back({TokenType::LBRACE, "{", currentLine}); break;
                case '}': 
                    insideStructBrace = false;
                    tokens.push_back({TokenType::RBRACE, "}", currentLine}); 
                    break;
                case '[': tokens.push_back({TokenType::LBRACKET, "[", currentLine}); break;
                case ']': tokens.push_back({TokenType::RBRACKET, "]", currentLine}); break;
                case ',': tokens.push_back({TokenType::COMMA, ",", currentLine}); break;
                default:
                    throwSyntaxError(pos, std::string("Unknown symbol '") + c + "'");
            }
        }
    }

    return tokens;
}

std::string tokenTypeToString(TokenType type) {
    switch (type) {
        case TokenType::STRUCT_DEF: return "STRUCT_DEF";
        case TokenType::PIPE:       return "PIPE";
        case TokenType::USE:        return "USE";
        case TokenType::READ:       return "READ";
        case TokenType::FUNC:       return "FUNC";
        case TokenType::STRUCT:     return "STRUCT";
        case TokenType::CAST:       return "CAST";
        case TokenType::CLAMP:      return "CLAMP";
        case TokenType::LOOP:       return "LOOP";
        case TokenType::IF:         return "IF";
        case TokenType::ELSE:       return "ELSE";
        case TokenType::STRING:     return "STRING";
        case TokenType::NUMBER:     return "NUMBER";
        case TokenType::COMPARE:    return "COMPARE";
        case TokenType::OP:         return "OP";
        case TokenType::OUTPUT:     return "OUTPUT";
        case TokenType::ASSIGN:     return "ASSIGN";
        case TokenType::COLON_TYPE: return "COLON_TYPE";
        case TokenType::LPAREN:     return "LPAREN";
        case TokenType::RPAREN:     return "RPAREN";
        case TokenType::LBRACE:     return "LBRACE";
        case TokenType::RBRACE:     return "RBRACE";
        case TokenType::LBRACKET:   return "LBRACKET";
        case TokenType::RBRACKET:   return "RBRACKET";
        case TokenType::COMMA:      return "COMMA";
        case TokenType::IDENT:      return "IDENT";
        case TokenType::NEWLINE:    return "NEWLINE";
        default:                    return "EOF";
    }
}

int main(int argc, char* argv[]) {
    std::string sourceCode;

    if (argc > 1) {
        std::ifstream file(argv[1]);
        if (!file.is_open()) {
            std::cerr << "Error: Could not open file '" << argv[1] << "'\n";
            return 1;
        }
        std::stringstream buffer;
        buffer << file.rdbuf();
        sourceCode = buffer.str();
    } else {
        // Default test showcasing positional struct init + explicit narrowing/clamping
        sourceCode = R"(struct Sensor { id: i16, temp: f32 }
s = Sensor(1, 36.5)
@arr:i16 raw |> clamp(0, 255) |> as i8 |> !)";
    }

    try {
        Lexer lexer(sourceCode);
        std::vector<Token> tokens = lexer.tokenize();

        std::cout << "[";
        for (size_t i = 0; i < tokens.size(); ++i) {
            std::cout << "('" << tokenTypeToString(tokens[i].type) << "', '" << tokens[i].value << "')";
            if (i + 1 < tokens.size()) std::cout << ", ";
        }
        std::cout << "]\n";
    } catch (const std::exception& e) {
        std::cerr << e.what() << "\n";
        return 1;
    }
return 0;
}