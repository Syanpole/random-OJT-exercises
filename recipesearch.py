def search_by_name(filename: str, word: str):
    matches = []
    search_term = word.lower()

    with open(filename, encoding="utf-8") as file:
        recipe_block = []

        for line in file:
            stripped = line.strip()

            if stripped:
                recipe_block.append(stripped)
            else:
                if recipe_block:
                    name = recipe_block[0]
                    if search_term in name.lower():
                        matches.append(name)
                recipe_block = []

        # Handle the last recipe if file doesn't end with an empty line.
        if recipe_block:
            name = recipe_block[0]
            if search_term in name.lower():
                matches.append(name)

    return matches


def search_by_time(filename: str, prep_time: int):
    matches = []

    with open(filename, encoding="utf-8") as file:
        recipe_block = []

        for line in file:
            stripped = line.strip()

            if stripped:
                recipe_block.append(stripped)
            else:
                if recipe_block:
                    name = recipe_block[0]
                    time = int(recipe_block[1])
                    if time <= prep_time:
                        matches.append(f"{name}, preparation time {time} min")
                recipe_block = []

        if recipe_block:
            name = recipe_block[0]
            time = int(recipe_block[1])
            if time <= prep_time:
                matches.append(f"{name}, preparation time {time} min")

    return matches


def search_by_ingredient(filename: str, ingredient: str):
    matches = []
    search_term = ingredient.lower()

    with open(filename, encoding="utf-8") as file:
        recipe_block = []

        for line in file:
            stripped = line.strip()

            if stripped:
                recipe_block.append(stripped)
            else:
                if recipe_block:
                    name = recipe_block[0]
                    time = int(recipe_block[1])
                    ingredients = recipe_block[2:]
                    if any(search_term in item.lower() for item in ingredients):
                        matches.append(f"{name}, preparation time {time} min")
                recipe_block = []

        if recipe_block:
            name = recipe_block[0]
            time = int(recipe_block[1])
            ingredients = recipe_block[2:]
            if any(search_term in item.lower() for item in ingredients):
                matches.append(f"{name}, preparation time {time} min")

    return matches


if __name__ == "__main__":
    found_recipes = search_by_name("recipes1.txt", "cake")
    for recipe in found_recipes:
        print(recipe)
    found_recipes = search_by_time("recipes1.txt", 20)
    for recipe in found_recipes:
        print(recipe)
    found_recipes = search_by_ingredient("recipes1.txt", "eggs")
    for recipe in found_recipes:
        print(recipe)