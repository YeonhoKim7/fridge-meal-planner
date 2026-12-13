"""냉장고의 재료와 예산으로 메뉴 조합을 계산합니다."""

from dataclasses import dataclass
from pathlib import Path
import json
from typing import Mapping, Sequence


@dataclass(frozen=True)
class Search:
    stock: dict[str, int | None]
    servings: int
    budget: int
    minutes: int
    priority: str


@dataclass(frozen=True)
class Ingredient:
    unit: str
    pack: int
    price: int
    track_quantity: bool


@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    kind: str
    minutes: int
    ingredients: dict[str, int]
    steps: tuple[str, ...]


@dataclass(frozen=True)
class MealItem:
    name: str
    unit: str
    needed: int
    used: int
    missing: int
    packs: int
    pack_size: int
    cost: int
    assumed_stock: bool


@dataclass(frozen=True)
class Meal:
    id: str
    title: str
    recipes: tuple[Recipe, ...]
    minutes: int
    cost: int
    used_count: int
    items: tuple[MealItem, ...]


@dataclass(frozen=True)
class Adjustment:
    kind: str
    budget: int
    time_limit: int
    meal: Meal


def load_catalog(path: str | Path) -> tuple[dict[str, Ingredient], list[Recipe]]:
    """재료 가격표와 1인분 레시피를 읽습니다."""
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    ingredients = {
        name: Ingredient(**values) for name, values in data["ingredients"].items()
    }
    recipes = []
    for entry in data["recipes"]:
        recipes.append(Recipe(**{**entry, "steps": tuple(entry["steps"])}))
    return ingredients, recipes


def _calculate_meal(
    recipes: tuple[Recipe, ...],
    ingredients: Mapping[str, Ingredient],
    stock: Mapping[str, int | None],
    servings: int,
) -> Meal:
    # 두 요리에 공통으로 들어가는 재료는 먼저 합칩니다. 보유량과 포장은 조합 전체에 한 번만 적용합니다.
    totals: dict[str, int] = {}
    for recipe in recipes:
        for name, amount in recipe.ingredients.items():
            totals[name] = totals.get(name, 0) + amount * servings

    items = []
    for name, needed in totals.items():
        ingredient = ingredients[name]
        on_hand = stock.get(name, 0)
        used = needed if on_hand is None else min(needed, max(0, on_hand))
        missing = needed - used
        packs = (missing + ingredient.pack - 1) // ingredient.pack
        items.append(
            MealItem(
                name=name,
                unit=ingredient.unit,
                needed=needed,
                used=used,
                missing=missing,
                packs=packs,
                pack_size=ingredient.pack,
                cost=packs * ingredient.price,
                assumed_stock=on_hand is None,
            )
        )

    return Meal(
        id="+".join(recipe.id for recipe in recipes),
        title=" + ".join(recipe.name for recipe in recipes),
        recipes=recipes,
        minutes=sum(recipe.minutes for recipe in recipes),
        cost=sum(item.cost for item in items),
        used_count=sum(item.used > 0 for item in items),
        items=tuple(items),
    )


def build_plans(
    ingredients: Mapping[str, Ingredient],
    recipes: Sequence[Recipe],
    stock: Mapping[str, int | None],
    servings: int,
) -> list[Meal]:
    """메인 단품과 메인·사이드 조합의 비용과 조리 시간을 계산합니다."""
    if servings < 1:
        raise ValueError("인원은 1명 이상이어야 합니다.")

    mains = [recipe for recipe in recipes if recipe.kind == "main"]
    sides = [recipe for recipe in recipes if recipe.kind == "side"]
    groups = [(main, side) for main in mains for side in sides]
    groups.extend((main,) for main in mains)
    return [_calculate_meal(group, ingredients, stock, servings) for group in groups]


def recommend(
    plans: Sequence[Meal],
    budget: int,
    time_limit: int,
    priority: str,
    limit: int = 3,
) -> list[Meal]:
    """예산과 시간에 맞는 조합을 고르고, 조합이 없을 때 단품을 보여줍니다."""
    eligible = [meal for meal in plans if meal.cost <= budget and meal.minutes <= time_limit]
    combinations = [meal for meal in eligible if len(meal.recipes) > 1]

    def sort_key(meal: Meal) -> tuple[int, int, int, str]:
        if priority == "stock":
            return -meal.used_count, meal.cost, meal.minutes, meal.id
        if priority == "time":
            return meal.minutes, meal.cost, -meal.used_count, meal.id
        return meal.cost, -meal.used_count, meal.minutes, meal.id

    return sorted(combinations or eligible, key=sort_key)[:limit]


def suggest_adjustments(
    plans: Sequence[Meal],
    budget: int,
    time_limit: int,
    *,
    priority: str = "cost",
) -> list[Adjustment]:
    """추천이 없을 때 실제 메뉴를 만들 수 있는 가장 작은 조건 변경을 구합니다."""
    if not plans or recommend(plans, budget, time_limit, priority, limit=1):
        return []

    suggestions = []
    costs = [meal.cost for meal in plans if meal.minutes <= time_limit]
    if costs:
        new_budget = min(costs)
        meal = recommend(plans, new_budget, time_limit, priority, limit=1)[0]
        suggestions.append(Adjustment("budget", new_budget, time_limit, meal))

    durations = [meal.minutes for meal in plans if meal.cost <= budget]
    if durations:
        new_time = min(durations)
        meal = recommend(plans, budget, new_time, priority, limit=1)[0]
        suggestions.append(Adjustment("time", budget, new_time, meal))

    if suggestions:
        return suggestions

    # 두 값을 올려야 한다면 추가 예산이 가장 적은 메뉴를 먼저 고릅니다.
    # 같은 비용이라면 걸리는 시간이 가장 짧은 메뉴의 기준을 사용합니다.
    cheapest = min(plans, key=lambda meal: (meal.cost, meal.minutes, meal.id))
    meal = recommend(plans, cheapest.cost, cheapest.minutes, priority, limit=1)[0]
    return [Adjustment("both", cheapest.cost, cheapest.minutes, meal)]
