# 迷你区块链存证系统（mini-blockchain-notary）

一个从零手写的区块链存证学习项目，用来准备中原工学院网络空间安全学院（网络安全区块链方向）研究生复试。项目用 Python 实现，逐模块推进，每个模块都配单元测试。

当前进度：**模块 1 已完成（v0.1）**，包含区块结构、UTXO 交易模型、Merkle 树和整链校验。

## 模块 1 已实现功能

- 区块 `Block`：区块头（index、timestamp、prev_hash、merkle_root、nonce）+ 区块体（交易列表）
- 区块哈希：对区块头做确定性 JSON 序列化后计算 SHA-256
- 创世块：固定内容和时间戳，保证每次生成结果完全一致
- 交易 `Transaction`：UTXO 模型，`TxInput` 引用前序输出，`TxOutput` 记录地址和金额
- 交易指纹 `tx_id`：只对输入引用和输出求哈希，不包含签名，方便后续接入 ECDSA
- 篡改检测：`Transaction.from_dict` 校验内容与 `tx_id` 是否一致
- Merkle 树：叶子/内部节点前缀区分（0x00 / 0x01）、奇数节点复制最后一个、根哈希、包含证明生成与验证，证明长度 O(log n)
- 整链校验 `validate_chain`：序号连续、前哈希衔接、交易根匹配、区块头哈希匹配

## 目录结构

```
mini-blockchain-notary/
├── architecture-v1.png     # 系统架构图 v1
├── README.md
├── src/
│   ├── __init__.py
│   ├── block.py            # 区块、创世块、整链校验
│   ├── transaction.py      # TxInput、TxOutput、Transaction
│   └── merkle.py           # Merkle 树构建、根哈希、证明
└── tests/
    ├── test_block.py
    ├── test_block_with_tx.py
    ├── test_transaction.py
    └── test_merkle.py
```

## 运行方式

在项目目录下激活虚拟环境（Windows PowerShell）：

```powershell
.\.venv\Scripts\Activate.ps1
```

运行全部测试：

```powershell
python -m pytest -q
```

运行演示脚本：

```powershell
python src\block.py
python src\transaction.py
```

## 设计要点

1. 哈希的确定性：所有序列化统一使用 `sort_keys=True`、固定分隔符 `(",", ":")`，同内容必得同哈希。
2. 防第二原像攻击：Merkle 树叶子加 `0x00` 前缀，内部节点加 `0x01` 前缀。
3. 交易指纹与签名分离：`tx_id` 不含签名，后续钱包模块补上签名不会改变交易 ID。
4. 篡改可定位：整链校验会返回具体原因，例如“第 1 个区块交易被篡改”或“链断了”。

## 后续计划

- 模块 2：ECDSA 钱包、地址生成、交易签名与验签
- 模块 3：PoW 挖矿、难度调整、交易池、P2P 三节点同步与最长链
- 模块 4：Flask 存证应用（上传哈希上链、查询验真）
- 模块 5：攻击实验（51% 分叉回滚、重放攻击、女巫攻击）与 Solidity 合约漏洞
- 模块 6（选做）：Hyperledger Fabric 联盟链
