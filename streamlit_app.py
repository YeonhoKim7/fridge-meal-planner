"""냉장고 재료로 메인과 사이드를 고르는 Streamlit 웹앱."""

from dataclasses import replace
from pathlib import Path

import streamlit as st

from planner import Adjustment, Meal, Recipe, Search, build_plans, load_catalog, recommend, suggest_adjustments


APP_DIR = Path(__file__).resolve().parent
MASCOT = APP_DIR / "assets" / "pocket_fridge.png"
FOOD_PHOTO_DIR = APP_DIR / "assets" / "food"
PRIORITIES = {
    "cost": "장보기 비용이 적은 순",
    "stock": "보유 재료를 많이 쓰는 순",
    "time": "조리 시간이 짧은 순",
}


DEFAULT = Search({}, 2, 10_000, 25, "cost")
EXAMPLE = replace(DEFAULT, stock={"달걀": 2, "밥": 420, "대파": 30, "식용유": None, "소금": None})


def won(value: int) -> str:
    return f"{value:,}원"


def quantity(value: int, unit: str) -> str:
    return f"{value:,}{unit}"


def restore_inputs(search: Search) -> None:
    """기본값·예시·승인한 조정 조건을 입력칸에 함께 반영합니다."""
    st.session_state.update(
        pantry=list(search.stock), servings=search.servings, budget=search.budget,
        minutes=search.minutes, priority=search.priority,
    )
    for name, ingredient in ingredients.items():
        if ingredient.track_quantity:
            st.session_state[f"quantity_{name}"] = search.stock.get(name)


def submit(search: Search) -> None:
    st.session_state.search = search
    st.session_state.selected_meal = None


def show_example() -> None:
    restore_inputs(EXAMPLE)
    submit(EXAMPLE)


def clear_search() -> None:
    restore_inputs(DEFAULT)
    st.session_state.search = None
    st.session_state.selected_meal = None


def apply_adjustment(search: Search, option: Adjustment) -> None:
    updated = replace(search, budget=option.budget, minutes=option.time_limit)
    restore_inputs(updated)
    submit(updated)


def mascot_image(width: int, alt: str) -> None:
    if MASCOT.is_file():
        st.image(str(MASCOT), width=width, alt=alt)


def explain_adjustment(search: Search, option: Adjustment) -> str:
    changes = []
    if option.budget > search.budget:
        changes.append(f"예산 +{won(option.budget - search.budget)}")
    if option.time_limit > search.minutes:
        changes.append(f"시간 +{option.time_limit - search.minutes}분")
    return " · ".join(changes)


def show_food_photo(recipe: Recipe) -> None:
    photo = FOOD_PHOTO_DIR / f"{recipe.id}.webp"
    if photo.is_file():
        st.image(str(photo), width="stretch", alt=f"{recipe.name} 음식 예시 사진")
        st.caption(recipe.name)
    else:
        st.caption(f"{recipe.name} · 사진을 불러오지 못했어요")


def show_meal_photos(meal: Meal) -> None:
    with st.container(horizontal=True, gap="small"):
        for recipe in meal.recipes:
            with st.container(width=128 if len(meal.recipes) > 1 else 168, gap="xsmall"):
                show_food_photo(recipe)


def show_meal_card(meal: Meal, selected: bool) -> None:
    card_key = f"meal_{meal.id.replace('+', '-')}"
    with st.container(border=True, gap="small", key=card_key):
        art, copy = st.columns([1.15, 1.55], gap="medium", vertical_alignment="center")
        with art:
            show_meal_photos(meal)
        with copy:
            show_meal_card_text(meal, selected)


def show_meal_card_text(meal: Meal, selected: bool) -> None:
    if selected:
        st.badge("선택한 메뉴", icon=":material/check:", color="red")
    st.subheader(meal.title)
    with st.container(horizontal=True, gap="small"):
        st.badge(f"장보기 {won(meal.cost)}", icon=":material/shopping_basket:", color="red")
        st.badge(f"조리 {meal.minutes}분", icon=":material/schedule:", color="orange")
        st.badge(f"보유 재료 {meal.used_count}종 활용", icon=":material/kitchen:", color="green")
    missing = [item.name for item in meal.items if item.missing]
    if missing:
        st.caption("살 재료 · " + ", ".join(missing))
    else:
        st.caption("냉장고 재료로 바로 만들 수 있어요.")
    if not selected:
        st.button("이 메뉴 고르기", key=f"pick_{meal.id}", icon=":material/restaurant:",
                  on_click=select_meal, args=(meal.id,))


def select_meal(meal_id: str) -> None:
    st.session_state.selected_meal = meal_id


def show_details(meal: Meal, search: Search) -> None:
    st.divider()
    st.header("장보기와 조리")
    st.subheader(meal.title)
    st.caption(f"{search.servings}인분 · 예상 장보기 {won(meal.cost)} · 준비부터 조리까지 약 {meal.minutes}분")
    shopping, cooking = st.columns([1.05, 1], gap="large")
    with shopping:
        with st.container(border=True):
            st.subheader(":material/shopping_basket: 장보기 목록")
            missing = [item for item in meal.items if item.missing]
            if missing:
                st.dataframe([
                    {"재료": item.name, "부족한 양": quantity(item.missing, item.unit),
                     "살 양": f"{quantity(item.pack_size, item.unit)} × {item.packs}",
                     "예상 비용": won(item.cost)}
                    for item in missing
                ], hide_index=True, width="stretch", alt="부족한 재료와 예상 장보기 비용")
            else:
                st.success("장볼 재료가 없어요.", icon=":material/check_circle:")
            with st.expander("재료별 필요량과 사용량"):
                st.dataframe([
                    {"재료": item.name, "필요량": quantity(item.needed, item.unit),
                     "집에서 쓸 양": quantity(item.used, item.unit) + (" (가정)" if item.assumed_stock else ""),
                     "부족량": quantity(item.missing, item.unit)}
                    for item in meal.items
                ], hide_index=True, width="stretch", alt="전체 재료의 필요량, 사용량, 부족량")
    with cooking:
        with st.container(border=True):
            st.subheader(":material/skillet: 조리 순서")
            for recipe in meal.recipes:
                st.markdown(f"**{recipe.name}** · 약 {recipe.minutes}분")
                st.markdown("\n".join(f"{index}. {step}" for index, step in enumerate(recipe.steps, 1)))


st.set_page_config(page_title="냉장고 먹방 플래너", page_icon="🍳", layout="wide")

try:
    ingredients, recipes = load_catalog(APP_DIR / "data" / "recipes.json")
except (OSError, ValueError) as exc:
    st.error(f"메뉴 데이터를 읽지 못했어요. data 폴더의 recipes.json을 확인해 주세요. ({exc})")
    st.stop()

if "search" not in st.session_state:
    restore_inputs(DEFAULT)
    st.session_state.search = None
    st.session_state.selected_meal = None

with st.container(border=True):
    hero_copy, hero_art = st.columns([3, 1], vertical_alignment="center")
    with hero_copy:
        st.title("냉장고 먹방 플래너")
        st.markdown("**냉장고에 뭐 있어요?** 포키가 지금 있는 재료로 오늘 한 끼를 골라드려요.")
        st.caption("메인과 사이드, 장보기 비용과 조리 시간을 한눈에 볼 수 있어요.")
        st.button("예시로 시작", key="example", on_click=show_example, icon=":material/auto_awesome:")
    with hero_art:
        with st.container(horizontal_alignment="center"):
            mascot_image(176, "당근 자석을 붙인 민트색 냉장고 캐릭터 포키")

form_panel, results_panel = st.columns([1, 1.55], gap="large")

with form_panel:
    with st.container(border=True):
        st.header("내 냉장고")
        pantry = st.multiselect("집에 있는 재료", sorted(ingredients), key="pantry",
                               placeholder="예: 달걀, 밥, 대파")
        stock: dict[str, int | None] = dict.fromkeys(pantry)
        tracked = [name for name in pantry if ingredients[name].track_quantity]
        if tracked:
            with st.expander("보유 수량 입력", expanded=True):
                st.caption("비워 두면 해당 재료가 충분하다고 계산해요.")
                for name in tracked:
                    unit = ingredients[name].unit
                    stock[name] = st.number_input(
                        f"{name} ({unit})", min_value=0, value=None,
                        step=1, placeholder="보유량 (선택)", key=f"quantity_{name}",
                    )
        row_left, row_right = st.columns(2)
        with row_left:
            servings = st.selectbox("인원", [1, 2, 3, 4], format_func=lambda n: f"{n}인분", key="servings")
        with row_right:
            minutes = st.number_input("조리 가능 시간 (분)", min_value=1, step=5, key="minutes")
        budget = st.number_input("추가 장보기 예산 (원)", min_value=0, step=500, key="budget")
        priority = st.selectbox("추천 기준", list(PRIORITIES), format_func=PRIORITIES.__getitem__, key="priority")
        draft = Search(stock, servings, budget, minutes, priority)
        with st.container(horizontal=True):
            if st.button("메뉴 추천받기", type="primary", key="recommend", icon=":material/restaurant_menu:"):
                submit(draft)
            st.button("초기화", key="clear", on_click=clear_search, icon=":material/restart_alt:")
        with st.expander("계산 기준"):
            st.markdown(
                "- 예산은 집에 있는 양을 뺀 뒤 **실제로 사야 할 포장 수**를 기준으로 계산해요. "
                "가격은 앱에 등록한 예시 단가예요.\n"
                "- 보유량을 입력하지 않은 재료와 양념은 충분하다고 계산해요. "
                "재료 활용 수는 집에서 조금이라도 쓰는 종류의 개수예요.\n"
                "- 조리 시간은 메뉴별 예상 시간을 더한 값이에요. 조리 도구나 인원에 따라 달라질 수 있어요."
            )

search = st.session_state.search
selected = None

with results_panel:
    st.header("오늘의 추천")
    if search is None:
        with st.container(border=True):
            st.subheader("달걀과 밥으로 차리는 한 끼")
            st.write("보유 재료를 고르면 만들 수 있는 메뉴와 추가로 살 재료를 알려드려요.")
            starter = [recipe for recipe in recipes if recipe.id in {"egg_fried_rice", "crispy_dumplings"}]
            if starter:
                for column, recipe in zip(st.columns(len(starter), gap="small"), starter):
                    with column:
                        show_food_photo(recipe)
                st.caption("요리 사진은 메뉴 예시입니다.")
    else:
        st.caption(f"{search.servings}인분 · 예산 {won(search.budget)} · {search.minutes}분 이내 · {PRIORITIES[search.priority]}")
        if draft != search:
            st.info("입력값이 바뀌었어요. 메뉴 추천받기를 누르면 새 조건으로 계산해요.", icon=":material/edit:")
        plans = build_plans(ingredients, recipes, search.stock, search.servings)
        meals = recommend(plans, search.budget, search.minutes, search.priority)
        if meals:
            selected = next((meal for meal in meals if meal.id == st.session_state.selected_meal), meals[0])
            if len(meals[0].recipes) == 1:
                st.info("현재 조건에서 가능한 메인 단품을 모았어요.", icon=":material/dinner_dining:")
            for meal in meals:
                show_meal_card(meal, meal.id == selected.id)
            if len(meals) > 1:
                with st.expander("후보 한눈에 비교"):
                    st.dataframe([
                        {"메뉴": meal.title, "예상 장보기": won(meal.cost),
                         "조리 시간": f"{meal.minutes}분", "보유 재료": f"{meal.used_count}종"}
                        for meal in meals
                    ], hide_index=True, width="stretch", alt="추천 메뉴별 예상 장보기 비용과 조리 시간 비교")
        else:
            with st.container(border=True):
                mascot_image(76, "조건 조정을 도와주는 포키")
                st.subheader("지금 조건에 맞는 메뉴가 없어요")
                st.write("포키가 찾은 조건으로 다시 추천받아 보세요.")
            for option in suggest_adjustments(plans, search.budget, search.minutes, priority=search.priority):
                with st.container(border=True, gap="small"):
                    st.markdown(f"**{explain_adjustment(search, option)}**")
                    st.write(option.meal.title)
                    st.caption(f"예산 {won(option.budget)} · {option.time_limit}분 이내")
                    show_meal_photos(option.meal)
                    st.button("이 조건으로 다시 추천", key=f"adjust_{option.kind}",
                              on_click=apply_adjustment, args=(search, option),
                              icon=":material/refresh:", width="stretch")

if selected is not None:
    show_details(selected, search)
