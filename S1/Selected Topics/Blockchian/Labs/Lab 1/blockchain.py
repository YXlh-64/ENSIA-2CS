import json
import flask
import time
import hashlib


class Blockchain:

    def __init__(self, difficulty = 5):
        self.chain = []
        self.index = -1
        self.difficulty = difficulty
        
        # calling the create_block method to create the genesis block
        self.create_block(proof=1, previous_hash='0')
    
    """
    Create a new block in the blockchain.
    Parameters:
        * proof: The proof of work for the new block (the nonce)
        * previous_hash: The hash of the previous block in the chain
    Returns:
        The newly created block represented as a dictionary 
    """
    def create_block(self, proof, previous_hash):

        """
            A block is a dictionary of: 
                * proof
                * previous_hash
                * index = self.index + 1
                * timestamp = time.time()
                * 
        """
        current_block = {
            "proof": proof,
            "previous_hash": previous_hash,
            "index": self.index + 1,
            "timestamp": time.time()
        }
        self.chain.append(current_block)
        self.index += 1
        return current_block

    def print_previous_block(self):
        if self.index >= 0:
            print("Previous block:", self.chain[self.index])
            return self.chain[self.index]
        else:
            return None

    def proof_of_work(self, previous_proof):
        # Implement the PoW algorithm to find a valid proof
        """
        ■​ Start with a new_proof value of 1.
        ■​ Enter a loop that continues until a "valid proof" is found.
        ■​ Inside the loop:
            ■​ Create a hash of a combination of new_proof and
            previous_proof (e.g., using SHA-256).
            ■​ Check if the beginning of the hash meets a certain "difficulty"
            criteria (e.g., starts with '00000').
            ■​ If the criteria is met, a valid proof is found, and the loop
            should exit.
            ■​ If not, increment new_proof and continue the loop.
        ■​ Return the new_proof that satisfies the Proof-of-Work criteria.
        """
        new_proof = 1
        while True:
            hash_operation = hashlib.sha256(f"{new_proof}{previous_proof}".encode()).hexdigest()
            if hash_operation[:5] == '0' * self.difficulty:
                return new_proof
            new_proof += 1

    def hash(self, block):
        # Create a SHA-256 hash of a block, ensuring keys are sorted for consistency
        encoded_block = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(encoded_block).hexdigest()    
    
    def is_chain_valid(self, chain):
        """
        ■​ Takes the chain (list of blocks) as input.
        ■​ Starts by checking the genesis block.
        ■​ Iterates through the blockchain, block by block, starting from the
        second block:
            ■​ For each block, verify:
                ■​ That the previous_hash in the current block matches
                the hash of the previous block.
                ■​ That the proof of the current block is valid according
                to your Proof-of-Work algorithm (re-calculate the hash
                and check the difficulty criteria).
            ■​ If any validation check fails for any block, the blockchain is
            invalid, and the method should return False.
        ■​ If all blocks are valid, the blockchain is valid, and the method
        should return True.
        """

        # checking the genesis block
        genesis_block = chain[0]

        for i in range(1, len(chain)):
            current_block = chain[i]
            current_block_previous_hash = current_block["previous_hash"]
            previous_block = chain[i - 1]
            previous_block_hash = self.hash(previous_block)
            previous_block_proof = previous_block["proof"]
            current_block_proof = current_block["proof"]
            proof_hash = hashlib.sha256(f"{current_block_proof}{previous_block_proof}".encode()).hexdigest()

            if current_block_previous_hash != previous_block_hash or proof_hash[:5] != '00000':
                return False

        return True
    
"""
Directive: Create a Flask application instance named app.
Create an instance of your Blockchain class named blockchain.
"""
# create a Flask web application instance named app
app = flask.Flask(__name__)
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False
blockchain = Blockchain(difficulty=8)

"""
Define the /mine_block Route:
# Define Flask route to mine a new block
# ... (Route definition for /mine_block) ...
def mine_block():
# Logic to mine a new block
# ... (Mining logic for the route handler) ...
○​ Directive: Create a Flask route using the @app.route decorator for the
URL /mine_block that accepts GET requests.
○​ Inside the mine_block function:
■​ Get the previous_block from your blockchain.
■​ Get the previous_proof from the previous_block.
■​ Run the proof_of_work algorithm to find a proof for the new block,
using the previous_proof.
■​ Get the previous_hash of the previous_block.
■​ Create a new block using blockchain.create_block with the
calculated proof and previous_hash.
■​ Construct a JSON response containing:
■​ A message indicating a block was mined.
■​ The index of the new block.
■​ The timestamp of the new block.
■​ The proof of the new block.
■​ The previous_hash of the new block.
■​ Return the JSON response with an HTTP status code of 200 (OK).
"""

@app.route('/mine_block', methods=['GET'])
def mine_block():
    previous_block = blockchain.print_previous_block()
    previous_proof = previous_block['proof']
    proof = blockchain.proof_of_work(previous_proof)

    previous_hash = blockchain.hash(previous_block)
    block = blockchain.create_block(proof, previous_hash)
    response = {
        'message': 'Congratulations, you just mined a block!',
        'index': block['index'],
        'timestamp': block['timestamp'],
        'proof': block['proof'],
        'previous_hash': block['previous_hash']
    }
    return flask.jsonify(response), 200
    
@app.route('/get_chain', methods=['GET'])
def display_chain():
    response = {
        'chain': blockchain.chain,
        'length': len(blockchain.chain)
    }
    return flask.jsonify(response), 200


@app.route('/valid', methods=['GET'])
def valid():
    is_valid = blockchain.is_chain_valid(blockchain.chain)
    if is_valid:
        response = {'message': 'All good. The Blockchain is valid.'}
    else:
        response = {'message': 'Houston, we have a problem. The Blockchain is not valid.'}
    return flask.jsonify(response), 200

# Run the Flask web application on host
app.run(host='127.0.0.1', port=5000)