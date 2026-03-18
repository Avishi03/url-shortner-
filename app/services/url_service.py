import string

BASE62_ALPHABET = string.digits + string.ascii_letters

def encode_base62(num: int) -> str:
    if num == 0:
        return BASE62_ALPHABET[0]
    
    base62 = []
    # To avoid short codes that are too short like '1', we can add an offset or use a seed.
    # For a real service, an offset of say 100000 ensures codes are at least 3 chars long.
    num += 100000  
    
    while num > 0:
        num, rem = divmod(num, 62)
        base62.append(BASE62_ALPHABET[rem])
    
    return ''.join(reversed(base62))

def decode_base62(s: str) -> int:
    num = 0
    for char in s:
        num = num * 62 + BASE62_ALPHABET.index(char)
    return num - 100000
