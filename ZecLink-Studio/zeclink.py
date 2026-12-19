"""ZecLink Studio: bounded ZIP 321 v0-style ZEC requests and address inspection."""
import base64
import hashlib
import re
from urllib.parse import quote, unquote

TEST_SAPLING = "ztestsapling10yy2ex5dcqkclhc7z7yrnjq2z6feyjad56ptwlfgmy77dmaqqrl9gyhprdx59qgmsnyfska2kez"
TEST_TRANSPARENT = "tmEZhbWHTpdKMw5it8YDspUXSMGQyFwovpU"
MAIN_UNIFIED = "u19rpel8gv4urwjpjhv2tfvalv2kck4n0hcznjpq4eevt2r6m9gz9ks62ztxmr3jn56sc938u6j5xl4rrta0md9llugp2z0u6r28mp0fenpeplayxmpv6dkqu96rutwwkajsqjvn7s6ppzdspr6sj9554q3fj9lrmkpk9lrjcw3ug03kn0x289e04pwnkvvc0e5rvtvrjuexh7jaea7x2"
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
B32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
MAX_ZAT = 21_000_000 * 100_000_000
MAX_URI = 8192
MAX_RECIPIENTS = 5
QCHAR = re.compile(r"(?:[A-Za-z0-9._~!$'()*+,;:@-]|%[0-9A-Fa-f]{2})*\Z")
PARAM = re.compile(r"([A-Za-z][A-Za-z0-9+-]*)(?:\.([1-9][0-9]{0,3}))?\Z")

class RequestError(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise RequestError(message)

def polymod(values):
    chk = 1
    gens = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    for v in values:
        top = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ v
        for i, g in enumerate(gens):
            if (top >> i) & 1:
                chk ^= g
    return chk

def bech_decode(address, constant):
    require(address == address.lower() or address == address.upper(), "Mixed-case Bech32 address.")
    address = address.lower()
    hrp, sep, data = address.rpartition("1")
    require(sep and hrp and len(data) >= 6 and all(c in B32 for c in data), "Invalid Bech32 alphabet or separator.")
    words = [B32.index(c) for c in data]
    expand = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    require(polymod(expand + words) == constant, "Address checksum failed. Check for typing mistakes.")
    acc = bits = 0
    result = bytearray()
    for word in words[:-6]:
        acc = (acc << 5) | word
        bits += 5
        if bits >= 8:
            bits -= 8
            result.append((acc >> bits) & 255)
            acc &= (1 << bits) - 1
    require(bits <= 4 and acc == 0, "Invalid Bech32 padding.")
    return hrp, bytes(result)

def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def unjumble(data):
    """Inverse F4Jumble from active ZIP 316 revision 0."""
    require(48 <= len(data) <= 4096, "Unsupported Unified Address length.")
    left = min(64, len(data)//2)
    c, d = data[:left], data[left:]
    def h(i, u):
        return hashlib.blake2b(u, digest_size=left, person=b"UA_F4Jumble_H"+bytes([i,0,0])).digest()
    def g(i, u):
        return b"".join(hashlib.blake2b(u, person=b"UA_F4Jumble_G"+bytes([i])+j.to_bytes(2,"little")).digest()
                        for j in range((len(d)+63)//64))[:len(d)]
    y = xor(c, h(1,d))
    x = xor(d, g(1,y))
    a = xor(y, h(0,x))
    b = xor(x, g(0,a))
    return a+b

def compact(data, pos):
    require(pos < len(data), "Truncated Unified Address receiver.")
    marker = data[pos]
    if marker < 253:
        return marker, pos+1
    width = {253:2,254:4,255:8}[marker]
    require(pos+1+width <= len(data), "Truncated CompactSize.")
    value = int.from_bytes(data[pos+1:pos+1+width], "little")
    require(value >= {2:253,4:65536,8:4294967296}[width] and value <= 0x2000000, "Invalid CompactSize.")
    return value, pos+1+width

def address_info(address):
    require(isinstance(address,str) and 1 <= len(address) <= 7000 and re.fullmatch(r"[A-Za-z0-9]+",address),
            "Enter a Zcash recipient address containing only letters and digits.")
    low = address.lower()
    if low.startswith(("zs1","ztestsapling1")):
        hrp, data = bech_decode(address, 1)
        require(hrp in ("zs","ztestsapling") and len(data)==43,"Invalid Sapling address encoding.")
        return {"network":"testnet" if hrp=="ztestsapling" else "mainnet","type":"Sapling","receivers":["Sapling"],"transparent":False,"shielded":True}
    if low.startswith(("u1","utest1")):
        hrp, data = bech_decode(address, 0x2BC830A3)
        require(hrp in ("u","utest"), "Unsupported Unified Address HRP.")
        raw = unjumble(data)
        require(raw.endswith(hrp.encode().ljust(16,b"\x00")), "Unified Address padding failed.")
        raw = raw[:-16]
        pos, last = 0, -1
        types = []
        while pos < len(raw):
            code, pos = compact(raw,pos)
            length, pos = compact(raw,pos)
            require(code>last and pos+length<=len(raw), "Invalid or duplicate Unified Address receiver.")
            if code in (0,1,2,3):
                require(length == (20 if code in (0,1) else 43), "Invalid receiver length.")
            types.append(code)
            pos += length
            last = code
        require(not (0 in types and 1 in types),"Unified Address contains incompatible transparent receiver types.")
        require(2 in types or 3 in types,"No supported shielded receiver found.")
        names = {0:"P2PKH",1:"P2SH",2:"Sapling",3:"Orchard"}
        return {"network":"testnet" if hrp=="utest" else "mainnet","type":"Unified","receivers":[names.get(t,f"Unknown ({t})") for t in types],"transparent":0 in types or 1 in types,"shielded":True}
    if address.startswith(("t1","t3","tm","t2")):
        require(len(address)<=40 and all(x in B58 for x in address), "Invalid Base58 address.")
        n=0
        for c in address:
            n = n*58+B58.index(c)
        data=b"\0"*(len(address)-len(address.lstrip("1")))+n.to_bytes((n.bit_length()+7)//8,"big")
        require(len(data)==26, "Invalid transparent address length.")
        require(hashlib.sha256(hashlib.sha256(data[:-4]).digest()).digest()[:4]==data[-4:], "Address checksum failed. Check for typing mistakes.")
        prefixes={b"\x1c\xb8":("mainnet","P2PKH"),b"\x1c\xbd":("mainnet","P2SH"),b"\x1d\x25":("testnet","P2PKH"),b"\x1c\xba":("testnet","P2SH")}
        require(data[:2] in prefixes,"Unsupported transparent address prefix.")
        net, kind=prefixes[data[:2]]
        return {"network":net,"type":"Transparent","receivers":[kind],"transparent":True,"shielded":False}
    raise RequestError("Unsupported address. Use Sapling, revision-0 Unified, or transparent Zcash addresses (not keys or Sprout).")

def zatoshi(value):
    require(isinstance(value,str) and len(value)<=32 and re.fullmatch(r"[0-9]+(?:\.[0-9]{1,8})?",value),
            "Amount must be decimal ZEC with up to 8 fractional digits (no commas or exponent).")
    whole, _, frac = value.partition(".")
    amt=int(whole)*100_000_000+int((frac+"00000000")[:8])
    require(amt<=MAX_ZAT,"Amount exceeds the ZEC monetary limit.")
    return amt

def zec(amount):
    out=f"{amount//100_000_000}.{amount%100_000_000:08d}".rstrip("0").rstrip(".")
    return out

def encode_memo(memo):
    require(isinstance(memo,str),"Memo must be text.")
    raw=memo.encode("utf-8")
    require(len(raw)<=512,"Memo exceeds 512 UTF-8 bytes.")
    require(not raw or raw[0]<=0xF4,"Unsupported memo type.")
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")

def decode_memo(encoded):
    require(re.fullmatch(r"[A-Za-z0-9_-]*",encoded) and len(encoded)%4!=1,"Memo must be unpadded base64url.")
    try:
        data=base64.b64decode(encoded+"="*((-len(encoded))%4),altchars=b"-_",validate=True)
    except ValueError as e:
        raise RequestError("Invalid memo encoding.") from e
    require(len(data)<=512 and base64.urlsafe_b64encode(data).decode().rstrip("=")==encoded,
            "Invalid memo encoding or size.")
    try:
        preview=data.decode("utf-8")
    except UnicodeDecodeError:
        preview=None
    return data, preview

def checked_network(network):
    require(network in ("testnet","mainnet","auto"),"Select an expected network.")
    return network

def inspect(uri, network="auto", shielded_only=False):
    checked_network(network)
    require(isinstance(uri,str) and 0<len(uri)<=MAX_URI and uri.startswith("zcash:"),"Expected a zcash: URI (maximum 8192 characters).")
    body=uri[6:]
    path, sep, query=body.partition("?")
    require(path or query,"Request is empty.")
    require(not path or re.fullmatch(r"[A-Za-z0-9]+",path),"Invalid address in URI path.")
    rows={0:{"address":path}} if path else {}
    warnings=[]
    if sep:
        require(query,"Empty URI query.")
        for pair in query.split("&"):
            key, equal, val=pair.partition("=")
            m=PARAM.fullmatch(key)
            require(m is not None,"Invalid or empty payment parameter.")
            name, index=m.group(1), int(m.group(2) or 0)
            row=rows.setdefault(index,{})
            require(name not in row, f"Duplicate parameter: {key}.")
            if name.startswith("req-"):
                raise RequestError(f"Unsupported required parameter: {name}.")
            if name in ("address","amount","memo","label","message"):
                require(equal,"Payment parameter requires a value.")
            if name=="address":
                require(re.fullmatch(r"[A-Za-z0-9]+",val),"Invalid address parameter.")
            elif name=="amount":
                zatoshi(val)
            elif name=="memo":
                decode_memo(val)
            else:
                require(QCHAR.fullmatch(val),"Invalid URI query characters or percent encoding.")
                try:
                    val=unquote(val,errors="strict")
                except UnicodeDecodeError as e:
                    raise RequestError("Invalid UTF-8 query text.") from e
                if name not in ("label","message"):
                    warnings.append(f"Ignored optional parameter: {name}.")
            row[name]=val
    require(1<=len(rows)<=MAX_RECIPIENTS,"This tool supports 1–5 recipients.")
    payments=[]
    networks=set()
    total=0
    open_amount=False
    for idx,row in sorted(rows.items()):
        require("address" in row,f"Recipient index {idx} has no address.")
        addr=address_info(row["address"])
        networks.add(addr["network"])
        if row["address"].lower() in (TEST_SAPLING.lower(), MAIN_UNIFIED.lower()) or row["address"] == TEST_TRANSPARENT:
            warnings.append(f"Recipient {idx+1} is a public example address. Demonstration only; do not send funds to it.")
        require(network=="auto" or addr["network"]==network,"Address network does not match the selected network.")
        require(not shielded_only or (addr["shielded"] and not addr["transparent"]), "Shielded-only mode rejects transparent receivers.")
        require("memo" not in row or addr["shielded"],"Transparent recipients cannot receive shielded memos.")
        if addr["transparent"]:
            warnings.append(f"Recipient {idx+1} includes a transparent receiver. Blockchain visibility may be public.")
        if any(r.startswith("Unknown") for r in addr["receivers"]):
            warnings.append(f"Recipient {idx+1} contains receiver types this tool does not interpret.")
        if "amount" in row:
            amt=zatoshi(row["amount"])
            total+=amt
        else:
            amt=None
            open_amount=True
        memo_bytes, memo_text=decode_memo(row["memo"]) if "memo" in row else (b"",None)
        payments.append({"index":idx,"address":row["address"],**addr,"amount":None if amt is None else zec(amt),
                         "zatoshi":None if amt is None else str(amt),"label":row.get("label",""),"message":row.get("message",""),
                         "memo":memo_text,"memo_bytes":len(memo_bytes),"memo_base64url":row.get("memo")})
    require(len(networks)==1,"Mixed mainnet and testnet recipients are not supported.")
    require(total<=MAX_ZAT,"Combined ZEC amount exceeds the monetary limit.")
    if len(payments)>1:
        warnings.append("Multi-recipient wallet support varies; verify every recipient in the wallet.")
    if any(p["memo_base64url"] is not None or p["label"] or p["message"] for p in payments):
        warnings.append("The request link and QR expose all embedded text. Only an actual shielded transaction memo is encrypted.")
    if open_amount:
        warnings.append("One or more amounts are unspecified; the wallet must ask the payer.")
    return {"uri":uri,"network":next(iter(networks)),"payments":payments,"total":None if open_amount else zec(total),
            "known_total":zec(total),"warnings":warnings}

def build(payments, network="testnet", shielded_only=True):
    checked_network(network)
    require(network!="auto","Choose mainnet or testnet before creating a request.")
    require(isinstance(payments,list) and 1<=len(payments)<=MAX_RECIPIENTS,"Add 1–5 recipients.")
    fields=[]
    path=""
    for i,p in enumerate(payments):
        require(isinstance(p,dict),"Invalid recipient data.")
        addr=p.get("address","")
        info=address_info(addr)
        require(info["network"]==network,"Address network does not match the selected network.")
        suffix="" if i==0 else f".{i}"
        if len(payments)==1:
            path=addr
        else:
            fields.append(f"address{suffix}={addr}")
        amount=p.get("amount","")
        if amount!="":
            fields.append(f"amount{suffix}={zec(zatoshi(amount))}")
        memo=p.get("memo","")
        if memo:
            fields.append(f"memo{suffix}={encode_memo(memo)}")
        for key in ("label","message"):
            value=p.get(key,"")
            require(isinstance(value,str) and len(value.encode("utf-8"))<=512,f"{key.title()} exceeds 512 UTF-8 bytes.")
            if value:
                fields.append(f"{key}{suffix}={quote(value,safe='')}")
    uri="zcash:"+path+("?"+"&".join(fields) if fields else "")
    return inspect(uri,network,shielded_only)
