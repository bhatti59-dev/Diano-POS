# 🛒 Diano POS — Web-based Point of Sale System

Diano POS is a **web-based POS (Point of Sale) management system** built using Django.  
It enables businesses to manage customers, inventory, invoices, and sales efficiently — all from a browser.

---

## ✨ Features

✅ User Authentication (Login / Logout)  
✅ Customer Management (Add / Edit / Delete)  
✅ Sales / Invoice Creation  
✅ Stock & Product Management  
✅ Expense & Purchase Management  
✅ Dashboard Analytics (Sales / Purchases / Stock Overview)

---

## 🏗️ Tech Stack

| Component      | Technology Used |
|---------------|-----------------|
| Backend       | Django (Python) |
| Frontend      | HTML, CSS, JavaScript |
| Database      | SQLite |
| Environment   | Virtualenv (venv) |

---

## 📂 Project Structure

```
Diano_POS/
│── app_name/              # Django Apps (customers, inventory, sales, etc.)
│── templates/             # HTML Templates
│── static/                # CSS / JS / Images
│── manage.py              # Django project runner
│── requirements.txt       # Python Dependencies
│── README.md              # Project Documentation
```

---

## 🚀 Installation & Setup

Follow these steps to run the project on your machine:

### ✅ 1. Clone the Repository

```sh
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
```

### ✅ 2. Create Virtual Environment

```sh
python -m venv venv
```

### ✅ 3. Activate Virtual Environment

| OS | Command |
|----|---------|
| Windows | `venv\Scripts\activate` |
| macOS/Linux | `source venv/bin/activate` |

---

### ✅ 4. Install Dependencies

```sh
pip install -r requirements.txt
```

---

### ✅ 5. Apply Migrations

```sh
python manage.py migrate
```

---

### ✅ 6. Run the Server

```sh
python manage.py runserver
```

> Your project will now be available at:  
> 👉 http://127.0.0.1:8000

---

## 🖼️ Screenshots

📌 *Screenshots will be added here later*

---

## 🔒 Credentials (Default Admin)

```
Username: admin
Password: <your-password-here>
```

> (Update after uploading project — do NOT expose real password publicly)

---

## ✍️ Code Documentation / Comments

All functions and views include comments describing:

- What the function does
- Expected request/response behavior
- Any special business logic

Example:

```python
# This function handles customer creation form submission
def add_customer(request):
    ...
```

---

## 📌 Future Enhancements

- Add barcode scanning support
- Sales reports with charts
- Export invoices to PDF
- Multi-branch support

---

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first.

---

## 📄 License

This project is licensed under **MIT License** — free to use and modify.

---

### ⭐ If you like this project, give it a star on GitHub!
