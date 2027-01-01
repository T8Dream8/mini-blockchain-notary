"""模块2：ECDSA 钱包（secp256k1）—— 密钥对、公钥哈希、地址生成。

地址生成流程：
私钥（32 字节随机数）
  --椭圆曲线乘法--> 公钥（33 字节压缩格式，02 或 03 开头）
  --SHA-256--> --RIPEMD-160--> 公钥哈希 hash160（20 字节）
  --加版本字节 0x00--> Base58Check 编码 --> 地址（以 1 开头）

说明：这里的地址格式与比特币 P2PKH 结构一致，仅用于学习，不要用于存放真实资产。
"""

import hashlib

from ecdsa import SECP256k1, SigningKey

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
ADDRESS_VERSION = b"\x00"


def _sha256(data):
    return hashlib.sha256(data).digest()


def hash160(data):
    """先 SHA-256 再 RIPEMD-160，返回 20 字节摘要。"""
    return hashlib.new("ripemd160", _sha256(data)).digest()


def base58_encode(data):
    """把字节串编码成 Base58 字符串（不包含校验和）。"""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("base58_encode 只接受 bytes")

    number = int.from_bytes(data, "big")
    chars = []
    while number > 0:
        number, rem = divmod(number, 58)
        chars.append(ALPHABET[rem])

    leading_zeros = len(data) - len(data.lstrip(b"\x00"))
    return "1" * leading_zeros + "".join(reversed(chars))


def base58_decode(text):
    """把 Base58 字符串解码回字节串。"""
    if not isinstance(text, str) or text == "":
        raise ValueError("Base58 字符串不能为空")

    number = 0
    for ch in text:
        index = ALPHABET.find(ch)
        if index == -1:
            raise ValueError(f"非法 Base58 字符: {ch}")
        number = number * 58 + index

    leading_ones = len(text) - len(text.lstrip("1"))
    body = number.to_bytes((number.bit_length() + 7) // 8, "big") if number > 0 else b""
    return b"\x00" * leading_ones + body


def base58check_encode(payload):
    """带 4 字节校验和的 Base58 编码：payload + 双 SHA-256 前 4 字节。"""
    payload = bytes(payload)
    checksum = _sha256(_sha256(payload))[:4]
    return base58_encode(payload + checksum)


def base58check_decode(text):
    """Base58Check 解码并校验校验和，失败抛 ValueError。"""
    raw = base58_decode(text)
    if len(raw) < 5:
        raise ValueError("Base58Check 数据太短")
    payload, checksum = raw[:-4], raw[-4:]
    if _sha256(_sha256(payload))[:4] != checksum:
        raise ValueError("Base58Check 校验和错误")
    return payload


def _pubkey_bytes(public_key):
    """统一把公钥转成 33 字节压缩公钥。支持 VerifyingKey、字节和十六进制字符串。"""
    if hasattr(public_key, "to_string"):
        return public_key.to_string("compressed")
    if isinstance(public_key, str):
        try:
            data = bytes.fromhex(public_key)
        except ValueError:
            raise ValueError("公钥不是合法的十六进制字符串")
    elif isinstance(public_key, (bytes, bytearray)):
        data = bytes(public_key)
    else:
        raise TypeError("公钥只支持字节或十六进制字符串")
    if len(data) != 33 or data[0] not in (0x02, 0x03):
        raise ValueError("公钥必须是 33 字节压缩格式（02 或 03 开头）")
    return data


def pubkey_hash(public_key):
    """由公钥计算 hash160，返回 40 位十六进制字符串。"""
    return hash160(_pubkey_bytes(public_key)).hex()


def address_from_pubkey(public_key):
    """由公钥生成地址：版本字节 0x00 + hash160，再做 Base58Check。"""
    payload = ADDRESS_VERSION + hash160(_pubkey_bytes(public_key))
    return base58check_encode(payload)


def is_valid_address(address):
    """检查地址格式和校验和是否合法，不访问网络。"""
    if not isinstance(address, str):
        return False
    try:
        payload = base58check_decode(address)
    except ValueError:
        return False
    return len(payload) == 21 and payload[:1] == ADDRESS_VERSION


class Wallet:
    """一个钱包 = 一把 secp256k1 私钥，以及由它派生出的公钥、公钥哈希和地址。"""

    def __init__(self, signing_key):
        if not isinstance(signing_key, SigningKey):
            raise TypeError("signing_key 必须是 ecdsa.SigningKey")
        self._signing_key = signing_key
        self.private_key = signing_key.to_string().hex()       # 64 位十六进制
        self.public_key = signing_key.get_verifying_key().to_string("compressed").hex()  # 66 位
        self.public_key_hash = pubkey_hash(self.public_key)    # 40 位
        self.address = address_from_pubkey(self.public_key)

    @property
    def signing_key(self):
        """返回底层 ecdsa SigningKey，后续签名模块会用到。"""
        return self._signing_key

    @classmethod
    def generate(cls):
        """用系统安全随机数生成一把新的 secp256k1 密钥对。"""
        return cls(SigningKey.generate(curve=SECP256k1))

    @classmethod
    def from_private_key(cls, private_key_hex):
        """从已有私钥恢复钱包（32 字节，十六进制字符串或字节）。"""
        if isinstance(private_key_hex, (bytes, bytearray)):
            key_bytes = bytes(private_key_hex)
        elif isinstance(private_key_hex, str):
            try:
                key_bytes = bytes.fromhex(private_key_hex)
            except ValueError:
                raise ValueError("私钥不是合法的十六进制字符串")
        else:
            raise TypeError("私钥只支持字节或十六进制字符串")

        if len(key_bytes) != 32:
            raise ValueError("私钥必须是 32 字节（64 位十六进制）")
        value = int.from_bytes(key_bytes, "big")
        if not (1 <= value < SECP256k1.order):
            raise ValueError("私钥数值必须在 1 到 secp256k1 的阶减 1 之间")

        return cls(SigningKey.from_string(key_bytes, curve=SECP256k1))

    def __repr__(self):
        # 故意不打印私钥，避免日志泄露
        return f"Wallet(address={self.address}, pubkey_hash={self.public_key_hash[:8]}...)"


if __name__ == "__main__":
    wallet = Wallet.generate()
    print("地址:", wallet.address)
    print("公钥:", wallet.public_key)
    print("公钥哈希:", wallet.public_key_hash)
    print("私钥（仅演示，真实环境不要打印）:", wallet.private_key)

    restored = Wallet.from_private_key(wallet.private_key)
    print("同一私钥恢复出的地址一致:", restored.address == wallet.address)
    print("地址格式合法:", is_valid_address(wallet.address))
