import hashlib
import json
import datetime
from operator import index

def sha256(data):
    """Returns the SHA-256 hash of the given data."""
    return hashlib.sha256(data.encode('utf-8')).hexdigest()

"""
    Parameters:
        transactions is a list of transaction strings
    Returns:
        The Merkle root as a hex string
"""
def build_merkle_tree(transactions):
    """Builds the Merkle tree and returns the Merkle root."""
    leaves = [sha256(tx) for tx in transactions]
    while len(leaves) > 1:
        if len(leaves) % 2 != 0:
            leaves.append(leaves[-1])
        leaves = [sha256(leaves[i] + leaves[i + 1]) for i in range(0, len(leaves), 2)]
    
    return leaves[0]


def merkle_proof(transactions, target_tx):
    """Generate a Merkle proof for the given target transaction."""
    # the proof is gonna be a dictionary of hashes. The key is the hash of the sibling node, and the value is whether it's a left or right sibling.
    # e.g., {sibling_hash: 'left' or 'right'}
    # Generate the proof by going from the bottom (leaves) up to the top (root)
    leaves = [sha256(tx) for tx in transactions]
    proof = {}
    if target_tx not in transactions:
        return None  # Target transaction not in the list
    
    target_index = transactions.index(target_tx)

    while len(leaves) > 1:
        if target_index % 2 == 0:
            proof[leaves[target_index + 1]] = 'right'
        else:
            proof[leaves[target_index - 1]] = 'left'
        leaves = [sha256(leaves[i] + leaves[i + 1]) for i in range(0, len(leaves), 2)]
        target_index //= 2
    
    # if len(leaves) == 1:
    #proof.append(leaves[0])  # Append the root at the end for verification
    return proof

""" 
Verify Merkle Proof:

To verify, concatenate the transaction with the provided proof and hash them
iteratively until you reach the Merkle root.
"""
def verify_merkle_proof(proof, target_tx, root):
    """
    Verify a Merkle proof for the given target transaction.
    """
    current_hash = sha256(target_tx)
    for sibling_hash, position in proof.items():
        if position == 'left':
            current_hash = sha256(sibling_hash + current_hash)
        else:
            current_hash = sha256(current_hash + sibling_hash)
    return current_hash == root


class Block:
    def __init__(self, index, timestamp, transactions, previous_hash):
        self.index = index
        self.timestamp = timestamp
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.merkle_root = build_merkle_tree(transactions) # Store Merkle root
        self.hash = self.calculate_hash()
    
    def calculate_hash(self):
        """Generate the block's hash."""
        block_string = str(self.index) + str(self.timestamp) + self.merkle_root + self.previous_hash
        
        return sha256(block_string)
    
    def verify_block(self):
        """Verifies that the block's Merkle root matches the transactions' Merkle root."""
        return self.merkle_root == build_merkle_tree(self.transactions)

class Blockchain:
    def __init__(self):
        self.chain = [self.create_genesis_block()]

    def create_genesis_block(self):
        return Block(0, str(datetime.datetime.now()), ["Genesis Block"],"0")
    
    def add_block(self, transactions):
        last_block = self.chain[-1]
        new_block = Block(len(self.chain), str(datetime.datetime.now()), transactions, last_block.hash)
        self.chain.append(new_block)


# Example usage
blockchain = Blockchain()
blockchain.add_block(["tx1", "tx2", "tx3"])
blockchain.add_block(["tx4", "tx5"])
for block in blockchain.chain:
    print(f"Block #{block.index}: {block.hash}")
    print(f"Is block valid? {block.verify_block()}")
    print(f"Merkle Root: {block.merkle_root}")
    print(f"Previous Hash: {block.previous_hash}")
    print()

""" # Example usage
transactions = ["tx1", "tx2", "tx3", "tx4"]
root = build_merkle_tree(transactions)
print(f"Merkle Root: {root}") """

""" transactions = ["tx1", "tx2", "tx3", "tx4"]
root = build_merkle_tree(transactions)
proof = merkle_proof(transactions, "tx3")
print(f"Merkle Proof for 'tx3': {proof}")
print(f"Verification: {verify_merkle_proof(proof, 'tx3', root)}")
 """