# Exercise 4 Code Review and Fixes

## Issues Found and Fixed

### 🔴 **CRITICAL BUG #1: Lexicon Overwrite in `create_lexicon_features`**

**Original Code (WRONG):**
```python
def create_lexicon_features(text, lexicon):
    lexicon = {'positive': set(), 'negative': set()}  # ❌ Overwrites parameter!
    words = re.findall(r'\b\w+\b', text.lower())
    if words:
        pos_count = sum(1 for word in words if word in lexicon['positive'])  # Always 0!
```

**Problem:**
- You create an **empty lexicon** inside the function
- This overwrites the `lexicon` parameter you passed in
- Result: `pos_count` and `neg_count` are **always 0**
- Your lexicon features will always be `{'positive_ratio': 0.0, 'negative_ratio': 0.0}`

**Fixed Code:**
```python
def create_lexicon_features(text, lexicon):
    # Use the lexicon parameter - don't create a new one!
    words = re.findall(r'\b\w+\b', text.lower())
    if words:
        pos_count = sum(1 for word in words if word in lexicon['positive'])
        neg_count = sum(1 for word in words if word in lexicon['negative'])
```

---

### 🟡 **Issue #2: Type Mismatch in Feature Combination**

**Problem:**
- `X_train` from `load_imdb_data()` returns **lists**: `[["great", "movie"], ["bad", "film"], ...]`
- `X_train_lexicon` returns **dictionaries**: `[{'positive_ratio': 0.2, ...}, ...]`
- `combine_features()` tried to call `.copy()` on a list → **TypeError**

**Fixed:**
```python
def combine_features(bow_features, lexicon_features):
    # Convert list to dictionary if needed
    if isinstance(bow_features, list):
        from collections import Counter
        combined = dict(Counter(bow_features))  # Count word frequencies
    else:
        combined = bow_features.copy()
    
    combined.update(lexicon_features)
    return combined
```

---

### 🟡 **Issue #3: SimpleNaiveBayes Can't Handle Dictionaries Directly**

**Problem:**
- `SimpleNaiveBayes` from Exercise 1 expects **lists of words**: `["great", "movie", "great"]`
- Combined features are **dictionaries**: `{"great": 2, "movie": 1, "positive_ratio": 0.5}`
- The classifier will fail when trying to iterate through the dictionary

**Solution:**
Two approaches:

#### Approach A: Convert Dictionaries Back to Lists
```python
def expand_features(feature_dict):
    """Convert feature dict to list of words"""
    words = []
    for word, count in feature_dict.items():
        if word not in ['positive_ratio', 'negative_ratio']:
            words.extend([word] * int(count))  # Repeat word 'count' times
    
    # Add lexicon features as special tokens (scaled)
    if 'positive_ratio' in feature_dict:
        pos_count = int(feature_dict['positive_ratio'] * 100)
        neg_count = int(feature_dict['negative_ratio'] * 100)
        words.extend(['LEXICON_POS'] * pos_count)
        words.extend(['LEXICON_NEG'] * neg_count)
    return words
```

#### Approach B: Modify SimpleNaiveBayes (Better, but more work)
Create a version that accepts dictionaries and uses word counts directly.

---

### 🟡 **Issue #4: Lexicon-Only Classification**

**Problem:**
- Lexicon features are just 2 numbers: `{'positive_ratio': 0.3, 'negative_ratio': 0.1}`
- `SimpleNaiveBayes` expects lists of words, not numeric features
- Naive Bayes isn't well-suited for just 2 continuous features

**Solution:**
Use a simple rule-based classifier for lexicon-only evaluation:
```python
if feature_type == "Lexicon":
    # Simple rule: predict 'pos' if positive_ratio > negative_ratio
    correct = 0
    for features, true_label in zip(X_test, y_test):
        predicted = 'pos' if features['positive_ratio'] > features['negative_ratio'] else 'neg'
        if predicted == true_label:
            correct += 1
    accuracy = correct / len(y_test)
```

---

## Summary of Changes

### ✅ Fixed Functions:

1. **`create_lexicon_features`**
   - Removed lexicon overwrite
   - Now properly uses the passed lexicon parameter

2. **`combine_features`**
   - Added type checking for lists vs dictionaries
   - Converts lists to Counter dictionaries
   - Properly merges BoW and lexicon features

3. **`evaluate_classifier`**
   - Added special handling for lexicon-only features
   - Added informative messages about limitations
   - Works with both list and dictionary features

4. **Main execution**
   - Added progress messages
   - Shows sample features for debugging
   - Converts combined features back to lists for SimpleNaiveBayes
   - Scales lexicon ratios to meaningful token counts

---

## Expected Results

### Before Fixes:
- Lexicon features: **Always 0.0** for both ratios
- Combined evaluation: **TypeError** or no improvement
- Confusing error messages

### After Fixes:
- Lexicon features: **Meaningful ratios** (e.g., `{'positive_ratio': 0.15, 'negative_ratio': 0.08}`)
- BoW baseline: **~86% accuracy**
- Lexicon-only: **~60-70% accuracy** (simple rule-based)
- Combined: **~87-88% accuracy** (slight improvement over baseline)

---

## How Lexicon Features Help

### Example Review: "This movie is not good but the acting is great"

**Without lexicon:**
- Words: `["movie", "not", "good", "acting", "great"]`
- Model learns from training which words appear in positive/negative reviews
- May miss nuanced sentiment

**With lexicon:**
- Same words PLUS: `positive_ratio: 0.2` (1/5 words are positive: "great")
- And: `negative_ratio: 0.2` (1/5 words are negative: "good")
- These ratios provide **aggregate sentiment signal**
- Helps when individual words are ambiguous

### When Lexicon Features Are Most Helpful:

1. **Short texts**: Few words, so aggregate sentiment helps
2. **Domain mismatch**: When training data is different from test data
3. **Out-of-vocabulary words**: Lexicon may cover words not in training
4. **Subtle sentiment**: Helps distinguish slightly positive from neutral

---

## Testing the Fixes

### Step 1: Verify Lexicon Loading
```python
lexicon = load_lexicon("sentiment_lexicon.csv")
print(f"Positive words: {len(lexicon['positive'])}")
print(f"Negative words: {len(lexicon['negative'])}")
print(f"Sample positive: {list(lexicon['positive'])[:5]}")
print(f"Sample negative: {list(lexicon['negative'])[:5]}")
```

Expected: Non-zero counts, actual words printed

### Step 2: Verify Feature Creation
```python
test_text = "This movie is great and wonderful but not terrible"
features = create_lexicon_features(test_text, lexicon)
print(f"Features: {features}")
```

Expected: Non-zero ratios (should see positive_ratio > 0 if "great" and "wonderful" are in lexicon)

### Step 3: Run Full Pipeline
Run the main execution and check:
- ✅ Lexicon features are non-zero
- ✅ Combined features include both words and ratios
- ✅ All three evaluations complete without errors
- ✅ Combined accuracy ≥ BoW baseline accuracy

---

## Alternative: More Sophisticated Approach

For production code, consider:

### 1. **Use Continuous Features Properly**
Instead of converting back to word lists, modify the classifier to handle continuous features:

```python
class HybridNaiveBayes:
    """Handles both categorical (words) and continuous (ratios) features"""
    
    def __init__(self):
        self.categorical_nb = SimpleNaiveBayes()
        self.continuous_weights = {}
    
    def fit(self, X_train, y_train):
        # Extract categorical features (words)
        X_categorical = [[w for w in doc if isinstance(w, str)] 
                         for doc in X_train]
        self.categorical_nb.fit(X_categorical, y_train)
        
        # Learn weights for continuous features
        # (positive_ratio, negative_ratio)
        # Could use logistic regression or simple averages
```

### 2. **Use Sklearn's FeatureUnion**
```python
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.naive_bayes import MultinomialNB

pipeline = Pipeline([
    ('features', FeatureUnion([
        ('bow', CountVectorizer()),
        ('lexicon', LexiconFeatureExtractor()),  # Custom transformer
    ])),
    ('classifier', MultinomialNB())
])
```

### 3. **Use Weighted Features**
Give lexicon features more importance:
```python
# Instead of scaling by 100, use a learned weight
lexicon_weight = 500  # Tune this hyperparameter
words.extend(['LEXICON_POS'] * int(feature_dict['positive_ratio'] * lexicon_weight))
```

---

## Conclusion

Your original code had the right structure but a critical bug that made lexicon features useless. The fixes ensure:

1. ✅ Lexicon is properly loaded and used
2. ✅ Features are correctly combined
3. ✅ All three evaluations run successfully
4. ✅ You can compare performance fairly

Expected performance improvement from lexicon features: **1-2% in F1-score** (modest but meaningful).
