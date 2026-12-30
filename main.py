"""Планировщик учебных заданий студента. Логика приложения на Python."""
import json
import time
from datetime import date

from js import Blob, URL, document, localStorage, window
from pyodide.ffi import create_proxy

# Ключ, под которым задания хранятся в памяти браузера
KEY = "study-tasks"
PRIORITY = {"high": "высокий", "medium": "средний", "low": "низкий"}
FIELDS = ("title", "subject", "deadline", "priority")


def get(element_id):
    """Возвращает элемент страницы по его id."""
    return document.getElementById(element_id)


def is_task(task):
    """Проверяет, что словарь действительно похож на задание."""
    return (
        isinstance(task, dict)
        and type(task.get("id")) is int
        and all(isinstance(task.get(f), str) for f in FIELDS)
        and task["priority"] in PRIORITY
        and isinstance(task.get("done"), bool)
    )


def load():
    """Читает задания из хранилища."""
    try:
        data = json.loads(localStorage.getItem(KEY) or "[]")
        return [t for t in data if is_task(t)]
    except (ValueError, TypeError):
        return []


def save():
    """Записывает задания в хранилище."""
    localStorage.setItem(KEY, json.dumps(tasks, ensure_ascii=False))


def is_overdue(task):
    """Задание просрочено, если не выполнено и срок раньше сегодня."""
    return not task["done"] and task["deadline"] < date.today().isoformat()


def element(tag, text="", class_name=""):
    """Создаёт элемент. textContent защищает от вставки чужого кода."""
    node = document.createElement(tag)
    node.textContent = text
    node.className = class_name
    return node


def render(event=None):
    """Отбирает, сортирует и выводит задания на экран."""
    query = get("search").value.strip().lower()
    mode = get("filter").value
    shown = [
        t for t in tasks
        if query in (t["title"] + " " + t["subject"]).lower()
        and (mode == "all"
             or (mode == "active" and not t["done"])
             or (mode == "done" and t["done"])
             or (mode == "overdue" and is_overdue(t)))
    ]
    shown.sort(key=lambda t: (t["done"], t["deadline"]))

    box = get("list")
    box.textContent = ""
    for task in shown:
        box.appendChild(card(task))
    if not shown:
        box.appendChild(element("p", "Заданий нет"))

    done = sum(t["done"] for t in tasks)
    overdue = sum(is_overdue(t) for t in tasks)
    get("stats").textContent = (
        f"Всего: {len(tasks)} · Выполнено: {done} · Просрочено: {overdue}"
    )


def card(task):
    """Создаёт карточку одного задания."""
    done_class = " done" if task["done"] else ""
    box = element("div", class_name=f"card {task['priority']}{done_class}")
    day = ".".join(reversed(task["deadline"].split("-")))
    info = f"{task['subject']} · до {day} · приоритет: {PRIORITY[task['priority']]}"
    box.appendChild(element("h3", task["title"]))
    box.appendChild(element("p", info))
    if is_overdue(task):
        box.appendChild(element("p", "Просрочено!", "overdue"))

    def button(text, action):
        node = element("button", text)
        node.type = "button"
        node.onclick = create_proxy(action)
        box.appendChild(node)

    button("Вернуть" if task["done"] else "Выполнено", lambda e: toggle(task))
    button("Изменить", lambda e: start_edit(task))
    button("Удалить", lambda e: delete(task))
    return box


def toggle(task):
    """Отмечает задание выполненным или возвращает в активные."""
    task["done"] = not task["done"]
    save()
    render()


def delete(task):
    """Удаляет задание после подтверждения."""
    if not window.confirm("Удалить задание?"):
        return
    tasks.remove(task)
    if edit_id == task["id"]:
        reset_form()
    save()
    render()


def start_edit(task):
    """Переносит задание в форму для изменения."""
    global edit_id
    edit_id = task["id"]
    for field in FIELDS:
        get(field).value = task[field]
    get("save").textContent = "Сохранить изменения"
    window.scrollTo(0, 0)


def reset_form():
    """Очищает форму."""
    global edit_id
    edit_id = None
    get("form").reset()
    get("error").textContent = ""
    get("save").textContent = "Добавить задание"


def submit(event):
    """Добавляет новое задание или сохраняет изменения."""
    event.preventDefault()
    data = {field: get(field).value.strip() for field in FIELDS}
    if not data["title"] or not data["subject"] or not data["deadline"]:
        get("error").textContent = "Заполните название, предмет и срок сдачи"
        return
    if edit_id is None:
        tasks.append({"id": int(time.time() * 1000), "done": False, **data})
    else:
        next(t for t in tasks if t["id"] == edit_id).update(data)
    save()
    reset_form()
    ren
