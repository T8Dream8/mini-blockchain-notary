"""模块1：区块数据结构与整链校验。

一个区块由两部分组成：
- 区块头：index、timestamp、prev_hash、merkle_root、nonce
- 区块体：transactions 交易列表

区块哈希只覆盖区块头，交易内容通过 merkle_root 间接锁定。
"""

import hashlib
import json
import time

try:
    from .merkle import merkle_root
except ImportError:  # 直接运行 python src/block.py 时走这里
    from merkle import merkle_root

ZERO_HASH = "0" * 64  # 创世块前哈希和创币交易 prev_tx_id 的占位值


class Block:
    """一个区块 = 区块头 + 区块体（交易列表）。"""

    def __init__(self, index, transactions, prev_hash, timestamp=None, nonce=0):
        self.index = index                      # 区块序号，创世块为 0
        self.timestamp = time.time() if timestamp is None else timestamp  # 出块时间
        self.transactions = list(transactions)  # 交易列表（字符串或 Transaction 都支持）
        self.prev_hash = prev_hash              # 上一个区块的哈希
        self.nonce = nonce                      # 随机数，后面 PoW 挖矿时才会变
        self.merkle_root = self._calc_merkle_root()  # 交易列表的 Merkle 根
        self.hash = self.compute_hash()         # 本区块哈希

    def _calc_merkle_root(self):
        """根据当前交易列表重新计算 Merkle 根。"""
        return merkle_root(self.transactions)

    def header(self):
        """返回区块头的五个字段。"""
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "prev_hash": self.prev_hash,
            "merkle_root": self.merkle_root,
            "nonce": self.nonce,
        }

    def compute_hash(self):
        """对区块头做 SHA-256，返回 64 位十六进制字符串。"""
        payload = json.dumps(self.header(), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def __repr__(self):
        return f"Block(index={self.index}, hash={self.hash[:8]}..., prev={self.prev_hash[:8]}...)"


def create_genesis_block():
    """创世块：固定内容、固定时间戳，保证每次生成结果完全一样。"""
    return Block(index=0, transactions=["创世区块"], prev_hash=ZERO_HASH, timestamp=0.0, nonce=0)


def validate_chain(chain):
    """整链校验，返回 (是否有效, 原因)。

    逐个区块检查四件事：
    1. 序号连续且创世块合法；
    2. 当前块 prev_hash 等于上一块 hash（链没断）；
    3. 区块头里存的 merkle_root 等于交易列表现算的根（交易没被改）；
    4. 区块哈希等于区块头现算的哈希（区块头没被改）。
    """
    if not chain:
        return False, "链为空"

    genesis = chain[0]
    if genesis.index != 0 or genesis.prev_hash != ZERO_HASH:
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
    # 简单演示：创建创世块 + 两个区块，打印并校验整条链
    chain = [create_genesis_block()]
    for i in range(1, 3):
        chain.append(Block(i, [f"tx-{i}"], chain[-1].hash, timestamp=1000.0 + i))
    for b in chain:
        print(b)
    print(validate_chain(chain))
