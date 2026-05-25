import json
import logging

# Set up simple logging for parser feedback
logger = logging.getLogger("fastbox_parser")

def parse_json_manually(file_path: str) -> dict:
    """
    Reads a JSON file from disk and parses it manually.
    If manual parsing fails due to unexpected formatting, it gracefully
    falls back to the standard library's json module and logs a warning.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except IOError as e:
        logger.error(f"Error reading file {file_path}: {e}")
        raise e

    try:
        return _custom_json_parse(content)
    except Exception as e:
        logger.warning(f"Manual JSON parser failed for {file_path} (Reason: {e}). "
                       f"Falling back to Python's standard json library.")
        # Fall back to standard JSON parser
        return json.loads(content)

def _custom_json_parse(text: str) -> dict:
    """
    A custom character-by-character parser for basic JSON configurations.
    Supports: Strings, Numbers (Int/Float), Arrays, Objects, Booleans, Nulls, and Whitespace.
    """
    idx = 0
    length = len(text)

    def skip_whitespace():
        nonlocal idx
        while idx < length and text[idx] in " \t\n\r":
            idx += 1

    def parse_value():
        nonlocal idx
        skip_whitespace()
        if idx >= length:
            raise ValueError("Unexpected End of File (EOF) while parsing JSON.")
        
        char = text[idx]
        
        if char == '{':
            return parse_object()
        elif char == '[':
            return parse_array()
        elif char == '"':
            return parse_string()
        elif char.isdigit() or char == '-' or char == '.':
            return parse_number()
        elif text[idx:idx+4] == 'true':
            idx += 4
            return True
        elif text[idx:idx+5] == 'false':
            idx += 5
            return False
        elif text[idx:idx+4] == 'null':
            idx += 4
            return None
        else:
            raise ValueError(f"Unexpected token: '{char}' at index {idx}")

    def parse_string() -> str:
        nonlocal idx
        idx += 1  # Skip the opening quote
        start = idx
        while idx < length and text[idx] != '"':
            if text[idx] == '\\':
                # Skip escape sequences
                idx += 2
            else:
                idx += 1
        
        if idx >= length:
            raise ValueError("Unterminated string literal in JSON.")
        
        val = text[start:idx]
        idx += 1  # Skip the closing quote
        
        # Simple unescaping process
        val = val.replace('\\"', '"').replace('\\\\', '\\').replace('\\/', '/')
        val = val.replace('\\n', '\n').replace('\\t', '\t').replace('\\r', '\r')
        return val

    def parse_number():
        nonlocal idx
        start = idx
        if text[idx] == '-':
            idx += 1
        
        has_dot = False
        while idx < length and (text[idx].isdigit() or text[idx] in ".eE+-"):
            if text[idx] == '.':
                has_dot = True
            idx += 1
            
        num_str = text[start:idx]
        if has_dot or 'e' in num_str or 'E' in num_str:
            try:
                return float(num_str)
            except ValueError:
                raise ValueError(f"Invalid float representation: '{num_str}'")
        else:
            try:
                return int(num_str)
            except ValueError:
                raise ValueError(f"Invalid integer representation: '{num_str}'")

    def parse_array() -> list:
        nonlocal idx
        idx += 1  # Skip the opening '['
        arr = []
        skip_whitespace()
        
        if idx < length and text[idx] == ']':
            idx += 1
            return arr
            
        while True:
            val = parse_value()
            arr.append(val)
            skip_whitespace()
            
            if idx >= length:
                raise ValueError("Expected ',' or ']' but reached EOF.")
            
            if text[idx] == ']':
                idx += 1
                return arr
            elif text[idx] == ',':
                idx += 1
            else:
                raise ValueError(f"Expected ',' or ']' in array, got '{text[idx]}' at index {idx}")

    def parse_object() -> dict:
        nonlocal idx
        idx += 1  # Skip the opening '{'
        obj = {}
        skip_whitespace()
        
        if idx < length and text[idx] == '}':
            idx += 1
            return obj
            
        while True:
            skip_whitespace()
            if idx >= length or text[idx] != '"':
                raise ValueError(f"Expected double-quoted string key in object, got '{text[idx] if idx < length else 'EOF'}'")
            
            key = parse_string()
            skip_whitespace()
            
            if idx >= length or text[idx] != ':':
                raise ValueError(f"Expected ':' after object key, got '{text[idx] if idx < length else 'EOF'}'")
            
            idx += 1  # Skip ':'
            val = parse_value()
            obj[key] = val
            skip_whitespace()
            
            if idx >= length:
                raise ValueError("Expected ',' or '}' in object but reached EOF.")
            
            if text[idx] == '}':
                idx += 1
                return obj
            elif text[idx] == ',':
                idx += 1
            else:
                raise ValueError(f"Expected ',' or '}}' in object, got '{text[idx]}' at index {idx}")

    result = parse_value()
    skip_whitespace()
    if idx < length:
        raise ValueError(f"Trailing junk characters after valid JSON structure at index {idx}")
    return result

