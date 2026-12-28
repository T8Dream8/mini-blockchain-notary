import hashlib
import json
import time


class Block:
    """一个区块 = 区块头 + 区块体（交易列表）。"""

    def __init__(self, index, transactions, prev_hash, timestamp=None, nonce=0):
        self.index = index                      # 区块序号，创世块为 0
        self.timestamp = time.time() if timestamp is None else timestamp
        self.transactions = list(transactions)  # 今日先用字符串占位，明天换成 Transaction
        self.prev_hash = prev_hash              # 上一个区块的哈希
        self.nonce = nonce                      # 随机数，PoW 挖矿时才会变
        self.merkle_root = self._calc_merkle_root()  # 简化版：交易列表整体哈希
        self.hash = self.compute_hash()         # 本区块哈希

    def _calc_merkle_root(self):
        # 简化版：把交易列表转成字典再序列化求哈希；1 月 29 日换成真正的 Merkle 树
        txs = [t.to_dict() if hasattr(t, "to_dict") else t for t in self.transactions]
        payload = json.dumps(txs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def header(self):
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "prev_hash": self.prev_hash,
            "merkle_root": self.merkle_root,
            "nonce": self.nonce,
        }

    def compute_hash(self):
        payload = json.dumps(self.header(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def __repr__(self):
        return f"Block(index={self.index}, hash={self.hash[:8]}..., prev={self.prev_hash[:8]}...)"


def create_genesis_block():
    """创世块：固定内容、固定时间戳，保证每次生成结果完全一样。"""
    return Block(index=0, transactions=["创世区块"], prev_hash="0" * 64, timestamp=0.0, nonce=0)


def validate_chain(chain):
    """整链校验，返回 (是否有效, 原因)。"""
    if not chain:
        return False, "链为空"

    genesis = chain[0]
    if genesis.index != 0 or genesis.prev_hash != "0" * 64:
        return False, "创世块不合法"
    if genesis.merkle_root != genesis._calc_merkle_root():
        return False, "创世块交易被篡改"
    if genesis.hash != genesis.compute_hash():
        return False, "创世块哈希被篡改"

    for i in range(1, len(chain)):
        cur, prev = chain[i], chain[i - 1]
        if cur.index != prev.index + 1:
            return False, f"第 {i} 个区块序号不连续"
        if cur.prev_hash != prev.hash:
            return False, f"第 {i} 个区块前哈希对不上，链断了"
        if cur.merkle_root != cur._calc_merkle_root():
            return False, f"第 {i} 个区块交易被篡改"
        if cur.hash != cur.compute_hash():
            return False, f"第 {i} 个区块区块头被篡改"

    return True, "链有效"


if __name__ == "__main__":
    chain = [create_genesis_block()]
    for i in range(1, 3):
        chain.append(Block(i, [f"tx-{i}"], chain[-1].hash, timestamp=1000.0 + i))
    for b in chain:
        print(b)
    print(validate_chain(chain))
