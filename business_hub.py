import json
import os
from datetime import datetime

DATA_FILE = "business_data.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"tasks": [], "transactions": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_task(data):
    title = input("Task or order title: ").strip()
    client = input("Client or source name: ").strip()
    if not title:
        print("[!] Task title cannot be empty.")
        return
    data["tasks"].append({
        "id": len(data["tasks"]) + 1,
        "title": title,
        "client": client or "General",
        "status": "In Progress",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    save_data(data)
    print("[OK] Task added successfully.")


def list_tasks(data):
    if not data["tasks"]:
        print("[EMPTY] No tasks recorded yet.")
        return
    print("\n--- Tasks List ---")
    for t in data["tasks"]:
        print(f"[{t['id']}] {t['title']} | Client: {t['client']} | Status: {t['status']} | {t['created_at']}")


def complete_task(data):
    list_tasks(data)
    try:
        tid = int(input("Enter task ID to mark completed: ").strip())
    except ValueError:
        print("[!] Please enter a valid number.")
        return
    for t in data["tasks"]:
        if t["id"] == tid:
            t["status"] = "Completed"
            save_data(data)
            print("[OK] Task marked as completed.")
            return
    print("[!] Task ID not found.")


def add_transaction(data, kind):
    label = "Income" if kind == "income" else "Expense"
    try:
        amount = float(input(f"{label} amount: ").strip())
    except ValueError:
        print("[!] Please enter a valid amount.")
        return
    note = input("Note / description: ").strip() or label
    data["transactions"].append({
        "type": kind,
        "amount": amount,
        "note": note,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    save_data(data)
    print(f"[OK] Recorded {label}: {amount:.2f}")


def show_summary(data):
    income = sum(x["amount"] for x in data["transactions"] if x["type"] == "income")
    expense = sum(x["amount"] for x in data["transactions"] if x["type"] == "expense")
    net = income - expense
    open_tasks = sum(1 for t in data["tasks"] if t["status"] != "Completed")
    print("\n=== Business Summary ===")
    print(f"Total Income   : {income:.2f}")
    print(f"Total Expense  : {expense:.2f}")
    print(f"Net Profit/Bal : {net:.2f}")
    print(f"Open Tasks     : {open_tasks}")


def main():
    data = load_data()
    while True:
        print("\n==============================")
        print("      BUSINESS HUB SYSTEM     ")
        print("==============================")
        print("1. Add task / client order")
        print("2. View tasks")
        print("3. Complete a task")
        print("4. Record income")
        print("5. Record expense")
        print("6. View financial summary")
        print("0. Exit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            add_task(data)
        elif choice == "2":
            list_tasks(data)
        elif choice == "3":
            complete_task(data)
        elif choice == "4":
            add_transaction(data, "income")
        elif choice == "5":
            add_transaction(data, "expense")
        elif choice == "6":
            show_summary(data)
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("[!] Invalid choice.")


if __name__ == "__main__":
    main()
