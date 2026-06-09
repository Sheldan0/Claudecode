"""Keyword-based grocery category classifier."""

_RULES: list[tuple[str, list[str]]] = [
    ("Produce", [
        "apple", "banana", "orange", "lemon", "lime", "grape", "strawberr",
        "blueberr", "raspberr", "blackberr", "mango", "peach", "pear",
        "pineapple", "watermelon", "melon", "avocado", "tomato", "potato",
        "onion", "garlic", "carrot", "celery", "broccoli", "cauliflower",
        "spinach", "lettuce", "kale", "cabbage", "cucumber", "zucchini",
        "pepper", "mushroom", "corn", "asparagus", "leek", "ginger",
        "herb", "basil", "cilantro", "parsley", "mint", "salad",
        "coleslaw", "arugula", "sprout",
    ]),
    ("Meat & Seafood", [
        "chicken", "beef", "pork", "turkey", "lamb", "veal", "duck",
        "steak", "ground", "sausage", "bacon", "ham", "salami", "pepperoni",
        "deli", "shrimp", "salmon", "tuna", "tilapia", "cod", "fish",
        "lobster", "crab", "scallop", "mussel", "clam", "seafood",
        "chop", "roast", "tenderloin", "rib", "wing", "thigh", "breast",
    ]),
    ("Dairy & Eggs", [
        "milk", "cream", "cheese", "yogurt", "butter", "margarine",
        "egg", "cottage", "sour cream", "whipping", "brie", "cheddar",
        "mozzarella", "parmesan", "feta", "gouda", "havarti",
        "cream cheese", "kefir",
    ]),
    ("Bakery & Bread", [
        "bread", "bagel", "baguette", "croissant", "muffin", "roll",
        "bun", "loaf", "pita", "tortilla", "naan", "rye", "sourdough",
        "cake", "cookie", "donut", "pastry", "cracker", "pretzel",
        "waffle", "pancake",
    ]),
    ("Frozen Foods", [
        "frozen", "ice cream", "gelato", "sorbet", "popsicle",
        "pizza", "nugget", "fries", "edamame", "pierogi", "lasagna",
    ]),
    ("Beverages", [
        "juice", "water", "soda", "pop", "cola", "sprite", "ginger ale",
        "coffee", "tea", "latte", "espresso", "sparkling", "kombucha",
        "smoothie", "drink", "beverage", "beer", "wine", "cider",
        "lemonade", "coconut water", "energy drink",
    ]),
    ("Pantry & Dry Goods", [
        "pasta", "rice", "quinoa", "lentil", "bean", "chickpea",
        "flour", "sugar", "salt", "pepper", "spice", "sauce",
        "oil", "vinegar", "mustard", "ketchup", "mayo", "mayonnaise",
        "soy sauce", "hot sauce", "dressing", "marinade", "broth",
        "soup", "can", "jar", "cereal", "oat", "granola", "nut",
        "peanut butter", "jam", "honey", "maple", "chocolate",
        "chip", "popcorn", "snack", "crouton", "breadcrumb",
    ]),
    ("Cleaning & Household", [
        "detergent", "cleaner", "bleach", "fabric", "dish", "sponge",
        "paper towel", "toilet paper", "tissue", "garbage bag", "foil",
        "plastic wrap", "ziploc", "trash", "windex", "lysol", "tide",
        "downy", "bounce", "febreze",
    ]),
    ("Personal Care", [
        "shampoo", "conditioner", "soap", "body wash", "lotion",
        "toothpaste", "toothbrush", "deodorant", "razor", "floss",
        "mouthwash", "sunscreen", "moisturizer", "mascara", "lipstick",
        "tampon", "pad", "vitamin", "supplement", "ibuprofen", "tylenol",
        "advil", "band-aid", "bandage",
    ]),
    ("Baby & Pet", [
        "diaper", "wipe", "formula", "baby", "dog food", "cat food",
        "pet", "kibble", "litter", "treat",
    ]),
]


def categorize(item_name: str) -> str:
    lower = item_name.lower()
    for category, keywords in _RULES:
        if any(kw in lower for kw in keywords):
            return category
    return "Other"
