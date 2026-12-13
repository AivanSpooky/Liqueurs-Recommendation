// Диалоговая система: отправка реплик, история операций, профиль.
const $ = (id) => document.getElementById(id);
const EXAMPLES = [
  "Что ты умеешь?", "Сколько градусов в Егермейсетре?", "Что слаще, Бейлиз или Амарула?",
  "Какие ликёры не очень сладкие?", "Найди травяной ликёр крепче 40 градусов",
  "Поставь фильтр крепче 40", "Убери фильтры", "Отмени последнее изменение", "История",
];

async function call(path, body) {
  const options = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch(path, options);
  render(await response.json());
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function message(item) {
  const node = element("div", `msg ${item.who}`);
  if (item.kind) node.append(element("span", "kind", item.kind));
  node.append(document.createTextNode(item.text));
  if (item.details) node.append(parse(item.details));
  return node;
}

function parse(details) {
  const node = element("div", "parse");
  const rows = [["операция", details.action], ["леммы", details.lemmas], ["", details.slots]];
  rows.filter(([, value]) => value).forEach(([name, value]) => node.append(line(name, value)));
  (details.fixes || []).forEach((fix) => node.append(element("div", "fix", "исправлено: " + fix)));
  return node;
}

function line(name, value) {
  const node = element("div");
  if (name) node.append(element("b", "", name + ": "));
  node.append(document.createTextNode(value));
  return node;
}

function turn(item) {
  const li = element("li", item.changed ? "changed" : "");
  const button = element("button");
  button.title = "Повторить этот шаг";
  button.append(element("span", "num", item.number), body(item));
  button.addEventListener("click", () => call("/api/repeat", { number: item.number }));
  li.append(button);
  return li;
}

function body(item) {
  const node = element("span");
  node.append(element("span", "kind", item.kind + (item.changed ? " · данные изменены" : "")), document.createTextNode(item.question));
  return node;
}

function tags(id, names, kind) {
  $(id).replaceChildren(...(names.length ? names.map((n) => element("span", `tag ${kind}`, n)) : [element("span", "muted", "нет")]));
}

function render(state) {
  $("log").replaceChildren(...state.messages.map(message));
  $("log").scrollTop = $("log").scrollHeight;
  $("history").replaceChildren(...state.history.filter((t) => t.key !== "history" || t.changed).map(turn).reverse());
  $("undo").disabled = !state.can_undo;
  $("redo").disabled = !state.can_redo;
  tags("likes", state.profile["лайк"], "like");
  tags("dislikes", state.profile["дизлайк"], "dislike");
}

function examples() {
  $("examples").replaceChildren(...EXAMPLES.map((text) => {
    const chip = element("button", "chip", text);
    chip.type = "button";
    chip.addEventListener("click", () => call("/api/ask", { text }));
    return chip;
  }));
}

$("ask").addEventListener("submit", (event) => {
  event.preventDefault();
  const text = $("text").value.trim();
  if (text) call("/api/ask", { text });
  $("text").value = "";
});
$("explain").addEventListener("change", (event) => $("log").classList.toggle("explain", event.target.checked));
[["undo", "/api/undo"], ["redo", "/api/redo"], ["clear", "/api/clear"], ["reset", "/api/reset"]]
  .forEach(([id, path]) => $(id).addEventListener("click", () => call(path, {})));
// Ссылка вида /?q=вопрос1&q=вопрос2&explain=1 сразу проигрывает беседу (удобно для демонстрации).
async function start() {
  const params = new URLSearchParams(location.search);
  if (params.has("explain")) { $("explain").checked = true; $("log").classList.add("explain"); }
  await call("/api/state");
  for (const text of params.getAll("q")) await call("/api/ask", { text });
}

examples();
start();
