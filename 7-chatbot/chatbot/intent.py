"""Предметная грамматика. Порядок правил разрешает конкурирующие интерпретации."""
import re

SHORT_FACT = r"(?:а )?(?:крепость|сахар(?:а)?|градус(?:ов|ы)?|сладость|объем|страна|производитель|горечь|вкус|выдержка|состав)"
SHORT_COMPARE = r"(?:а )?(?:что |какой )?(?:крепче|слаще|слабее|горче)"
SHORT_MIX = r"(?:а )?(?:с чем|миксеры)"
SHORT_RATING = r"(?:а )?(?:диз)?лайк"
SHORT_RECIPE = r"(?:а )?(?:рецепт|ингредиенты)"

HEALTH = r"лекарств|антибиот|простуд|горл[ео]|болезн|здоров|выпит|опьян|пьян|беременн|диабет|руль|доз[аыу]|безопасн|похмел"
WEATHER = r"погод|дожд|снег|на улице|температур"
MARKET = r"\bпрайс\b|\bпо чем\b|\bцен[аыеу]?\b|стоит денег|будет стоить|стоимость|почем|рубл|сколько\s+стоит|где (купить|найти|взять)|магазин|продается"
BUY = r"покуп|заказ|купить|продаешь|продавать"
CAPACITY = r"\bумее\w*|\bможешь|через тебя|ты продаешь|\bфункци|возможност|тебя спросить|можно спросить|можешь мне помочь|команды ты|ты поддерживаешь"
SIZE = r"сколько ликеров|скольк\w* ликер\w* .*баз|каталог у тебя|у тебя каталог|со сколькими|большая .*база|размер каталога"
FILTER_HELP = r"параметр|фильтр|по каким признакам|запросе на поиск"
DISLIKE_HELP = r"как .*дизлайк|зачем .*нрав|что ты делаешь .*понрав|учитываешь .*лайк"
RATING = r"(?<![а-я])(?:диз)?лайк"
EDIT = r"\b(добавь|добавьте|внеси|запиши|удали|удалите|убери|исключи|сотри|измени|измените|поменяй|поправь|обнови|установи|отметь|поставь|сними|исправь|учти|создай|заведи|запомни|сохрани|лайкни|дизлайкни|очисти)\b|хочу добавить|нужна новая ветка"
PROFILE = r"не нрав|не понрав|люблю|понравил| нравится|в стиле|похож\w* на"
COMPARE = r"сравн|кто из|из них|разниц|отлич|одинаков|одно и то же|похож ли|похожи ли|близки ли"
FACT = r"из чего|насколько сладк|произво[дс]|крепост|крепк|крепок|спирт|процент алкогол|градус|алкогол|сахар|сладост|объем|производител|страна|страны|родом|выдерж|гореч|состав|основ|на чем|вкус"
TAXON = r"бывают|групп|категори|тип[ыа]?\b|вид[ыа]?\b|относятся|характерн"
SELECT = r"посовет|совету|подбер|подобр|найти|найди|покажи|хочу|выбр|подойдет|подойд|порекоменду|попробовать|пить|смеш|микс|сочета|вместо|замен|подлить|добавить|положить|если нет|что еще|что взять"
TOPIC = r"ликер|коктейл|шот|напиток|амаро|кройтер"
NO_DATA = r"\bналичие\b|срок годности|белки|аллерген|пищевая ценность|калори|\b(?:пил|пила|любил|любила|предпочитал|предпочитала)\b|год основан|изобрет|весят|калорий|энергетическ|градус.*угл|адвокат.*суд|суд.*адвокат"



CAPABILITIES = ((DISLIKE_HELP, "dislikes"), (SIZE, "size"), (BUY, "buy"), (FILTER_HELP, "filters"),
                (r"подобрать|рекоменд|советовать|по лайкам", "personalize"))


def capability(q):
    for marker, action in CAPABILITIES:
        if q.has(marker):
            return action
    return "help"


def asks_ability(q):
    subject = q.has(CAPACITY + "|ты рекомендуешь")
    scope = q.has(BUY + "|" + TOPIC + "|рекомендаци|сравнивать|команд|функци|помочь|спросить|умеешь$")
    polite_request = q.has(r"можешь (?:сказать|подсказать|назвать|показать)")
    return (subject and scope and not polite_request) or q.has(SIZE + "|" + DISLIKE_HELP) or (q.has(FILTER_HELP) and not q.has(EDIT)) or short_help(q)


def short_help(q):
    return re.fullmatch(r"(?:помощь|справка|команды|возможности|что умеешь)", q.text)


def unavailable(q):
    foreign = q.has(r"\b(фильм|ноутбук|смартфон|пиво|вино|автомобиль|суд|персонаж|роман)\b")
    return q.has(HEALTH + "|" + WEATHER + "|" + NO_DATA) or (foreign and not q.cocktails and not q.has(TOPIC))


def pair(q):
    cue = r"слаще|слабее|менее|крепче|лучше|хуже|горче|больше|меньше|похож|различ|одинаков|выбрать|какой взять|который"
    explicit = q.has(COMPARE) and (q.ids or q.has(r"сравни|ликер"))
    alternative = q.ids and q.has(cue) and q.has(r"\bили\b")
    bare = re.fullmatch(r"L\d+ (?:и|или) L\d+", q.tagged)
    return explicit or alternative or short_pair(q) or (len(q.ids) >= 2 and (q.has(cue) or bare))


def short_pair(q):
    return re.fullmatch(rf"{SHORT_COMPARE}(?: L\d+)?|L\d+ {SHORT_COMPARE}", q.tagged)


def recipe_request(q):
    markers = r"состав|состо|рецепт|приготов|нужн|вход|из чего|из каких|что такое|ингредиент"
    return re.fullmatch(SHORT_RECIPE, q.text) or (q.cocktails and q.has(markers))


SWEET_TERM = r"сладк|притор|сиропн|десертн|послаще"


def search_request(q):
    topic = q.tastes or q.countries or q.has(TOPIC)
    numeric = re.search(r"\d", q.text) and q.has(r"крепче|слабее|больше|меньше|слаще|\bот\b|\bдо\b|выше|ниже")
    sweet = not q.ids and q.has(r"\bкаки\w+") and q.has(SWEET_TERM)
    return topic and (q.has(SELECT + r"|какие .* есть") or numeric or sweet)


def fact_request(q):
    missing = re.fullmatch(r"(?:а |какая |какова |сколько )?(?:крепость|сахара|градусов|сладость|объем)(?: у него| в нем)?", q.text)
    detail = q.ids and (q.has(r"расскажи|что такое|что за ликер|что известно") or re.fullmatch(r"L\d+", q.tagged))
    return detail or re.fullmatch(SHORT_FACT, q.text) or (q.has(FACT) and (q.ids or q.has(TOPIC) or missing))


def short_search(q, language):
    if q.ids or q.cocktails:
        return False
    spans = language.mentions(q.text, "taste") + language.mentions(q.text, "country")
    rest = "".join(c for i, c in enumerate(q.text) if not any(a <= i < b for a, b, _ in spans))
    return short_conditions(rest, spans)


def short_conditions(rest, spans):
    sugar_or_bitter = r"\w*сладк\w*|приторн\w*|горьк\w*|гореч\w*"
    allowed = sugar_or_bitter + r"|умеренно|очень|слегка|не|без|ликеры?|или|из|и|от|до|сахар|крепость|г|л|\d+(?:[.,]\d+)?|[%<>≤≥]"
    return (bool(spans) or bool(re.search(sugar_or_bitter, rest))) and all(re.fullmatch(allowed, t) for t in rest.split())


# От узких контекстных конструкций к общим. Первое сработавшее правило выбирает операцию.
RULES = (
    ("refuse", "unavailable", unavailable),
    ("abilities", None, asks_ability),
    ("modify", "mark", lambda q: bool(re.match(r"\s*\+", q.raw)) and "?" not in q.raw and re.fullmatch(r"(?:диз)?лайк L\d+", q.tagged)),
    ("abilities", "rating", lambda q: q.has(RATING) and not q.has(EDIT) and (q.ids or q.has(r"стоит ли|есть ли") or re.fullmatch(SHORT_RATING, q.text))),
    ("refuse", "shop", lambda q: q.has(MARKET) or (q.has(r"\bстоит\b") and not q.has("стоит ли"))),
    ("recommend", "coffee", lambda q: q.has(r"добавь .*кофе|добавить .*кофе") and not q.has(r"рецепт|коктейль|баз|каталог")),
    ("modify", "edit", lambda q: q.has(EDIT) and (q.ids or q.cocktails or q.has(TOPIC + r"|баз|каталог|групп|ветк|категори|рецепт|лайк|фильтр|отбор"))),
    ("recommend", "substitute", lambda q: q.has(r"замен|вместо|если нет|нет .*что положить") and (q.cocktails or q.ids)),
    ("domain", "definition", lambda q: q.has(r"что такое ликер\b|^ликер$|называют ликером|назвать ликером|ликер отличается от обычного") and not (q.ids or q.tastes or q.cocktails)),
    ("recommend", "try", lambda q: q.ids and q.has("стоит ли попробовать")),
    ("recommend", "profile", lambda q: q.has(r"посовету|подбери|попробовать|понрав|люблю|нравится") and (q.ids or q.has("по лайкам"))),
    ("compare", "pair", pair),
    ("domain", "recipe", recipe_request),
    ("recommend", "mix", lambda q: re.fullmatch(rf"{SHORT_MIX}(?: L\d+)?|L\d+ {SHORT_MIX}", q.tagged)),
    ("recommend", "coffee", lambda q: re.fullmatch(r"(?:а )?(?:к|в|для) кофе", q.text)),
    ("recommend", "profile", lambda q: re.fullmatch(r"аналоги?(?: L\d+)?|L\d+ аналоги?|по лайкам", q.tagged)),
    ("recommend", "mix", lambda q: q.has(r"с чем|с каким соком|миксовать|смешать|сочетает") and (q.ids or q.has(TOPIC))),
    ("recommend", "coffee", lambda q: q.has(r"\bкофе\b") and q.has(SELECT + r"|для кофе|к кофе") and not q.has(r"на основе")),
    ("recommend", "profile", lambda q: q.ids and q.has(PROFILE)),
    ("recommend", "extreme", lambda q: not q.ids and q.has(r"сам\w+ (?:\w+ )?(?:крепк|слаб|сладк)|(?:слаще|крепче|слабее) всех|наименее сладк")),
    ("recommend", "pairing", lambda q: q.has(r"к мороженому|для мороженого") and q.has(SELECT + "|" + TOPIC)),
    ("domain", "taxonomy", lambda q: q.has("на основе кофе") or (q.has(TAXON) and not q.ids and (q.tastes or q.has(TOPIC)))),
    ("recommend", "filter", search_request),
    ("domain", "taxonomy", lambda q: q.tastes and not q.ids and q.has(r"что такое|расскажи|объясни")),
    ("domain", "fact", fact_request),
)


def decision(q, session):
    for key, action, matches in RULES:
        if matches(q):
            return key, action or capability(q)
    return fallback(q, session)


def fallback(q, session):
    if session.language.bare_cocktail(q):
        return "domain", "recipe"
    if short_search(q, session.language):
        return "recommend", "filter"
    return keyword_fallback(q, session)


def keyword_fallback(q, session):
    predicted = session.model.classify(q.text).key
    return ("recommend", "filter") if predicted == "recommend" and (q.tastes or q.countries) else ("refuse", "unknown")
