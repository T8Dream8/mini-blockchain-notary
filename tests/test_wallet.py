import hashlib

from src.wallet import (
    Wallet,
    address_from_pubkey,
    base58_decode,
    base58_encode,
    base58check_decode,
    base58check_encode,
    hash160,
    is_valid_address,
    pubkey_hash,
)

# 比特币著名测试向量：私钥 1 对应公钥是生成点 G
PRIV_ONE = "00" * 31 + "01"
PUB_ONE = "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
HASH_ONE = "751e76e8199196d454941c45d1b3a323f1433bd6"
ADDR_ONE = "1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH"
PRIV_TWO = "00" * 31 + "02"


def test_known_vector_private_key_one():
    w = Wallet.from_private_key(PRIV_ONE)
    assert w.public_key == PUB_ONE
    assert w.public_key_hash == HASH_ONE
    assert w.address == ADDR_ONE
    assert is_valid_address(w.address)


def test_generate_wallet_fields():
    w = Wallet.generate()
    assert len(w.private_key) == 64
    int(w.private_key, 16)
    assert len(w.public_key) == 66
    assert w.public_key[:2] in ("02", "03")
    assert len(w.public_key_hash) == 40
    int(w.public_key_hash, 16)
    assert w.address.startswith("1")
    assert is_valid_address(w.address)
    assert w.public_key_hash == pubkey_hash(w.public_key)
    assert w.address == address_from_pubkey(w.public_key)


def test_same_private_key_same_address():
    a = Wallet.from_private_key(PRIV_ONE)
    b = Wallet.from_private_key(PRIV_ONE)
    assert a.address == b.address
    assert a.public_key == b.public_key


def test_different_private_keys_different_addresses():
    a = Wallet.from_private_key(PRIV_ONE)
    b = Wallet.from_private_key(PRIV_TWO)
    assert a.address != b.address
    assert a.public_key != b.public_key


def test_generated_wallets_are_unique():
    assert Wallet.generate().address != Wallet.generate().address


def test_invalid_private_keys_rejected():
    bad_keys = [
        "01",                    # 长度不足 32 字节
        "00" * 32,               # 数值为 0
        "ff" * 32,               # 大于等于曲线阶
        "zz" * 32,               # 非十六进制
    ]
    for bad in bad_keys:
        try:
            Wallet.from_private_key(bad)
            assert False, f"非法私钥 {bad[:8]} 应该报错"
        except ValueError:
            pass


def test_private_key_can_be_bytes():
    w = Wallet.from_private_key(bytes.fromhex(PRIV_ONE))
    assert w.address == ADDR_ONE


def test_pubkey_hash_matches_hash160_formula():
    pub = bytes.fromhex(PUB_ONE)
    expected = hashlib.new("ripemd160", hashlib.sha256(pub).digest()).hexdigest()
    assert expected == HASH_ONE
    assert hash160(pub).hex() == HASH_ONE
    assert pubkey_hash(PUB_ONE) == HASH_ONE
    assert pubkey_hash(pub) == HASH_ONE


def test_pubkey_hash_rejects_bad_pubkey():
    for bad in ("abcd", "zz" * 33, "04" + "11" * 32):
        try:
            pubkey_hash(bad)
            assert False, "非法公钥应该报错"
        except ValueError:
            pass


def test_address_from_pubkey_accepts_bytes_and_hex():
    assert address_from_pubkey(bytes.fromhex(PUB_ONE)) == ADDR_ONE
    assert address_from_pubkey(PUB_ONE) == ADDR_ONE


def test_base58_known_vector():
    assert base58_encode(b"hello world") == "StV1DL6CwTryKyV"
    assert base58_decode("StV1DL6CwTryKyV") == b"hello world"


def test_base58_leading_zeros_roundtrip():
    for data in (b"\x00\x00\x01", b"\x01", b"\x00\x00", bytes(range(1, 20))):
        encoded = base58_encode(data)
        assert base58_decode(encoded) == data
    assert base58_encode(b"\x00\x00\x01") == "112"


def test_base58_invalid_characters():
    for bad in ("0", "O", "I", "l", "abc 123"):
        try:
            base58_decode(bad)
            assert False, "非法字符应该报错"
        except ValueError:
            pass


def test_base58check_roundtrip_and_tamper():
    payload = b"\x00" + bytes.fromhex(HASH_ONE)
    encoded = base58check_encode(payload)
    assert encoded == ADDR_ONE
    assert base58check_decode(encoded) == payload

    tampered = ADDR_ONE[:-1] + ("1" if ADDR_ONE[-1] != "1" else "2")
    try:
        base58check_decode(tampered)
        assert False, "校验和被破坏应该报错"
    except ValueError as e:
        assert "校验和" in str(e)


def test_is_valid_address_rejects_bad_cases():
    # 篡改任意一个字符
    bad_char = ADDR_ONE[:-1] + ("1" if ADDR_ONE[-1] != "1" else "2")
    assert not is_valid_address(bad_char)
    # 含非法 Base58 字符
    assert not is_valid_address("0" + ADDR_ONE[1:])
    # 版本字节不是 0x00
    other_version = base58check_encode(b"\x6f" + bytes.fromhex(HASH_ONE))
    assert not is_valid_address(other_version)
    # 非字符串
    assert not is_valid_address(None)
    assert not is_valid_address("")


def test_wallet_repr_hides_private_key():
    w = Wallet.from_private_key(PRIV_ONE)
    text = repr(w)
    assert ADDR_ONE in text
    assert PRIV_ONE not in text
