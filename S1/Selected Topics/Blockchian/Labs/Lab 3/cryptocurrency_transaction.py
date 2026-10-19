from ecdsa import SigningKey, VerifyingKey, SECP256k1
import hashlib
import json

# ============================================================================
# PART 1: WALLETS AND ADDRESSES
# ============================================================================
# Each user has a private key (for signing), public key (for verification),
# and an address (a shortened identifier derived from the public key)

def sha256_hex(b):
    """Helper function to hash bytes and return hex string"""
    return hashlib.sha256(b).hexdigest()

def generate_wallet():
    """
    Generate a wallet with:
    - Private key (sk): used to sign transactions
    - Public key (vk): used to verify signatures
    - Address: a shortened hash of the public key (what others use to send you coins)
    """
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()
    address = sha256_hex(vk.to_string())[:40]
    return sk, vk, address

# ============================================================================
# PART 2: TRANSACTION STRUCTURE AND UTXO POOL
# ============================================================================

class TxOutput:
    """
    Represents an output of a transaction
    - value: amount of coins
    - recipient: address of the recipient
    """
    def __init__(self, value, recipient):
        self.value = value
        self.recipient = recipient
    
    def to_dict(self):
        """Convert to dictionary for hashing"""
        return {"value": self.value, "recipient": self.recipient}

class TxInput:
    """
    Represents an input to a transaction (spending a previous output)
    - prev_tx: transaction ID of the UTXO being spent
    - prev_index: index of the output in that transaction
    - signature: digital signature proving ownership
    - pubkey: public key of the spender
    """
    def __init__(self, prev_tx, prev_index, signature, pubkey):
        self.prev_tx = prev_tx
        self.prev_index = prev_index
        self.signature = signature
        self.pubkey = pubkey
    
    def to_dict(self):
        """Convert to dictionary for hashing"""
        return {
            "prev_tx": self.prev_tx,
            "prev_index": self.prev_index,
            "pubkey": self.pubkey
            # Note: signature is NOT included in the hash being signed
        }

class Transaction:
    """
    A transaction that moves coins from inputs to outputs
    """
    def __init__(self, inputs, outputs):
        self.inputs = inputs
        self.outputs = outputs
    
    def to_dict(self):
        """Convert transaction to dictionary for hashing"""
        return {
            "inputs": [inp.to_dict() for inp in self.inputs],
            "outputs": [out.to_dict() for out in self.outputs]
        }

class UTXOPool:
    """
    Keeps track of all unspent transaction outputs
    Key: (tx_id, output_index)
    Value: TxOutput
    """
    def __init__(self):
        self.utxos = {}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def tx_hash(tx_dict):
    """
    Create a unique transaction ID by hashing the transaction data
    """
    return hashlib.sha256(
        json.dumps(tx_dict, sort_keys=True).encode()
    ).hexdigest()

def sign(sk, message):
    """
    Sign a message with a private key
    """
    return sk.sign(message.encode()).hex()

def verify(vk, signature_hex, message):
    """
    Verify a signature with a public key
    """
    try:
        vk.verify(bytes.fromhex(signature_hex), message.encode())
        return True
    except:
        return False

# ============================================================================
# PART 3: COINBASE TRANSACTION (Initial Coins)
# ============================================================================
# Coinbase transactions create new coins "out of thin air"
# They have no inputs, only outputs
# This is how new cryptocurrency enters the system (mining reward)

print("=" * 60)
print("STEP 1: COINBASE TRANSACTION - Creating Initial Coins")
print("=" * 60)

# Generate wallets for Alice, Bob, and Carol
alice_sk, alice_vk, alice_address = generate_wallet()
bob_sk, bob_vk, bob_address = generate_wallet()
carol_sk, carol_vk, carol_address = generate_wallet()

print(f"Alice's address: {alice_address}")
print(f"Bob's address:   {bob_address}")
print(f"Carol's address: {carol_address}\n")

# Create coinbase transaction giving Alice 50 coins
coinbase_tx = {
    "inputs": [],  # No inputs - coins created from nothing
    "outputs": [{"value": 50, "recipient": alice_address}]
}
coinbase_txid = tx_hash(coinbase_tx)

# Initialize UTXO pool with Alice's 50 coins
utxos = {(coinbase_txid, 0): TxOutput(50, alice_address)}

print(f"Coinbase transaction created: {coinbase_txid[:16]}...")
print(f"   Alice receives 50 coins")
print(f"   Current UTXOs: {list(utxos.keys())}\n")

# ============================================================================
# PART 4 & 5: TRANSACTION VALIDATION
# ============================================================================

def validate_transaction(tx, utxos):
    """
    Validate a transaction by checking:
    1. All inputs reference existing UTXOs
    2. Signatures are valid
    3. Total output doesn't exceed total input
    """
    total_in, total_out = 0, 0
    
    for i, inp in enumerate(tx.inputs):
        key = (inp.prev_tx, inp.prev_index)
        utxo = utxos.get(key)
        
        # Check if UTXO exists and hasn't been spent
        if not utxo:
            print("Invalid input: spent or unknown UTXO")
            return False
        
        # Check if the public key matches the UTXO recipient
        addr = sha256_hex(bytes.fromhex(inp.pubkey))[:40]
        if addr != utxo.recipient:
            print("Signature does not match owner.")
            return False
        
        # Verify the signature
        # The message being signed is the transaction hash (without signatures)
        tx_message = tx_hash(tx.to_dict())
        vk = VerifyingKey.from_string(bytes.fromhex(inp.pubkey), curve=SECP256k1)
        if not verify(vk, inp.signature, tx_message):
            print("Invalid signature")
            return False
        
        total_in += utxo.value
    
    # Calculate total output
    total_out = sum(o.value for o in tx.outputs)
    
    # Check for overspending
    if total_out > total_in:
        print(f"Overspending! Input: {total_in}, Output: {total_out}")
        return False
    
    return True

# ============================================================================
# PART 6: SIMULATION SCENARIO
# ============================================================================

print("=" * 60)
print("STEP 2: ALICE SENDS 30 TO BOB (keeps 20 as change)")
print("=" * 60)

# Alice creates a transaction to send 30 to Bob and 20 back to herself
# First, create the transaction structure to get its hash
alice_to_bob_tx = Transaction(
    inputs=[TxInput(
        prev_tx=coinbase_txid, 
        prev_index=0,
        signature="",  # Placeholder, will be filled
        pubkey=alice_vk.to_string().hex()
    )],
    outputs=[
        TxOutput(30, bob_address),    # 30 to Bob
        TxOutput(20, alice_address)   # 20 change back to Alice
    ]
)

# Sign the transaction
tx_message = tx_hash(alice_to_bob_tx.to_dict())
alice_signature = sign(alice_sk, tx_message)

# Update the signature in the input
alice_to_bob_tx.inputs[0].signature = alice_signature

# Validate and process the transaction
if validate_transaction(alice_to_bob_tx, utxos):
    alice_to_bob_txid = tx_hash(alice_to_bob_tx.to_dict())
    
    # Remove spent UTXO
    utxos.pop((coinbase_txid, 0))
    
    # Add new UTXOs
    utxos[(alice_to_bob_txid, 0)] = alice_to_bob_tx.outputs[0]  # Bob's 30
    utxos[(alice_to_bob_txid, 1)] = alice_to_bob_tx.outputs[1]  # Alice's 20
    
    print(f"Transaction validated: {alice_to_bob_txid[:16]}...")
    print(f"   Bob receives:   30 coins")
    print(f"   Alice change:   20 coins")
    print(f"   Current UTXOs: {list(utxos.keys())}\n")
else:
    print("Alice to Bob transaction failed validation.\n")
    alice_to_bob_txid = None

# ============================================================================
print("=" * 60)
print("STEP 3: BOB SENDS 10 TO CAROL (keeps 20 as change)")
print("=" * 60)

if alice_to_bob_txid:
    # Bob creates a transaction to send 10 to Carol
    bob_to_carol_tx = Transaction(
        inputs=[TxInput(
            prev_tx=alice_to_bob_txid,
            prev_index=0,  # Bob's output from previous transaction
            signature="",  # Placeholder
            pubkey=bob_vk.to_string().hex()
        )],
        outputs=[
            TxOutput(10, carol_address),  # 10 to Carol
            TxOutput(20, bob_address)     # 20 change back to Bob
        ]
    )
    
    # Sign the transaction
    tx_message = tx_hash(bob_to_carol_tx.to_dict())
    bob_signature = sign(bob_sk, tx_message)
    bob_to_carol_tx.inputs[0].signature = bob_signature
    
    # Validate and process
    if validate_transaction(bob_to_carol_tx, utxos):
        bob_to_carol_txid = tx_hash(bob_to_carol_tx.to_dict())
        
        # Remove spent UTXO
        utxos.pop((alice_to_bob_txid, 0))
        
        # Add new UTXOs
        utxos[(bob_to_carol_txid, 0)] = bob_to_carol_tx.outputs[0]  # Carol's 10
        utxos[(bob_to_carol_txid, 1)] = bob_to_carol_tx.outputs[1]  # Bob's 20

        print(f"Transaction validated: {bob_to_carol_txid[:16]}...")
        print(f"   Carol receives: 10 coins")
        print(f"   Bob change:     20 coins")
        print(f"   Current UTXOs: {list(utxos.keys())}\n")
    else:
        print("Bob to Carol transaction failed validation.\n")

# ============================================================================
print("=" * 60)
print("STEP 4: ALICE TRIES TO DOUBLE-SPEND (Should Fail)")
print("=" * 60)

# Alice tries to spend the same UTXO again (double-spending attack)
alice_double_spend_tx = Transaction(
    inputs=[TxInput(
        prev_tx=coinbase_txid,  # Trying to spend the same coinbase output again
        prev_index=0,
        signature="",
        pubkey=alice_vk.to_string().hex()
    )],
    outputs=[
        TxOutput(50, bob_address)  # Trying to send all 50 coins to Bob again
    ]
)

# Sign the fraudulent transaction
tx_message = tx_hash(alice_double_spend_tx.to_dict())
alice_signature_double = sign(alice_sk, tx_message)
alice_double_spend_tx.inputs[0].signature = alice_signature_double

# Try to validate (should fail because UTXO was already spent)
print("Attempting double-spend attack...")
if validate_transaction(alice_double_spend_tx, utxos):
    print("SECURITY BREACH: Double-spend succeeded!")
else:
    print("Double-spend prevented! The UTXO was already spent.\n")

# ============================================================================
print("=" * 60)
print("FINAL UTXO STATE")
print("=" * 60)

print("\nFinal balances:")
alice_balance = sum(utxo.value for key, utxo in utxos.items() if utxo.recipient == alice_address)
bob_balance = sum(utxo.value for key, utxo in utxos.items() if utxo.recipient == bob_address)
carol_balance = sum(utxo.value for key, utxo in utxos.items() if utxo.recipient == carol_address)

print(f"Alice: {alice_balance} coins")
print(f"Bob:   {bob_balance} coins")
print(f"Carol: {carol_balance} coins")
print(f"Total: {alice_balance + bob_balance + carol_balance} coins\n")