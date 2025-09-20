import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime
import sqlite3
import re
import json
import os
from tkinter import simpledialog
from PIL import Image, ImageTk
import tkinter.font as tkFont
import hashlib


# ---------- Config ----------
CONFIG_FILE = "config.json"
SESSION_FILE = "session.json"

HISTORY_FILE = "inventory_history.json"
activity_log = []
def load_history():
    global activity_log
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            try:
                activity_log = json.load(f)
            except json.JSONDecodeError:
                activity_log = []
    else:
        activity_log = []

# Call once at app start
load_history()


def load_config():
    if not os.path.exists(CONFIG_FILE):
        messagebox.showerror("Config Error", f"Missing config file: {CONFIG_FILE}")
        exit(1)
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)

config = load_config()

# ---------- Session management ----------
import hashlib
import json
import os
import random
import string

SESSION_FILE = "session.json"

# ---------- Session management ----------
def hash_password_random(password):
    """Generate a random hash of the password with a random salt."""
    salt = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
    return hashlib.sha256((password + salt).encode()).hexdigest()

def save_session(username, password):
    """Save session with username and random hashed password."""
    session_data = {
        "username": username,
        "password": hash_password_random(password)  # random hash each login
    }
    with open(SESSION_FILE, "w") as f:
        json.dump(session_data, f, indent=4)

def clear_session():
    """Clear the contents of session.json without deleting the file."""
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, "w") as f:
            f.write("{}")  # empty JSON object

def load_session():
    """Load session and return username if exists."""
    if os.path.exists(SESSION_FILE):
        try:
            with open(SESSION_FILE, "r") as f:
                data = json.load(f)
            return data.get("username")
        except Exception:
            return None
    return None

# ---------- Setup ----------
root = tk.Tk()
root.title(config["window_title"])
root.configure(bg=config["colors"]["background"])
root.option_add('*TCombobox*Listbox.font', ("Arial", 14))

PRIMARY_COLOR = config["colors"]["primary"]
SECONDARY_COLOR = config["colors"]["secondary"]
ACCENT_COLOR = config["colors"]["accent"]
TEXT_COLOR = config["colors"]["text"]

FONT_HEADER = tuple(config["fonts"]["header"])
FONT_NORMAL = tuple(config["fonts"]["normal"])

# ---------- SQLite Setup ----------
conn = sqlite3.connect(config["database"]["filename"])
cursor = conn.cursor()

# Create users table if not exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT NOT NULL
)
""")
conn.commit()

# ---------- Inventory Table ----------
cursor.execute("""
CREATE TABLE IF NOT EXISTS inventory (
    category TEXT,
    barcode TEXT PRIMARY KEY,
    product_name TEXT,
    price TEXT,
    quantity TEXT,
    datetime TEXT
)
""")
conn.commit()

# ---------- Delivery Table ----------
cursor.execute("""
CREATE TABLE IF NOT EXISTS delivery (
    supplier_name TEXT,
    supplier_address TEXT,
    vat_number TEXT,
    delivery_datetime TEXT,
    receipt_number TEXT,
    sold_to TEXT,
    tin_number TEXT,
    total_price TEXT,
    received_by TEXT,
    date_received TEXT
)
""")
conn.commit()


# ---------- Global Variables ----------
activity_log = []  # Global log storage
companies = []
inventory_data = []
editing_index = None
scan_history = []
POS_HISTORY_FILE = config["pos_history_file"]
categories = config["initial_categories"]

# ---------- Load inventory data from database ----------
inventory_data = []

cursor.execute("SELECT category, barcode, product_name, price, quantity, actual_quantity, datetime FROM inventory")
inventory_data = []
for row in cursor.fetchall():
    inventory_data.append({
        "category": row[0],
        "barcode": row[1],
        "product_name": row[2],
        "price": row[3],
        "quantity": row[4],
        "actual_quantity": row[5] if row[5] is not None else row[4],
        "datetime": row[6]
    })



def log_activity(message):
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{timestamp}] {message}"
    activity_log.append(entry)

    # Save immediately to JSON
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(activity_log, f, indent=4)




# ---------- Scan History Persistence ----------
def load_scan_history():
    global scan_history
    if os.path.exists(POS_HISTORY_FILE):
        with open(POS_HISTORY_FILE, "r") as f:
            try:
                scan_history = json.load(f)
            except json.JSONDecodeError:
                scan_history = []
    else:
        scan_history = []

def save_scan_history():
    with open(POS_HISTORY_FILE, "w") as f:
        json.dump(scan_history, f, indent=4)

# ---------- Login Form ----------
def show_login_form():
    root.attributes('-fullscreen', True)
    root.title(config["messages"]["login"]["title"])

    for widget in root.winfo_children():
        widget.destroy()

    screen_h = root.winfo_screenheight()

    # Main container divided into equal halves
    top_frame = tk.Frame(root, bg=PRIMARY_COLOR, height=screen_h//2)
    top_frame.pack(side="top", fill="both")

    bottom_frame = tk.Frame(root, bg=config["colors"]["background"], height=screen_h//2)
    bottom_frame.pack(side="bottom", fill="both")

    # -------- Upper Half: Logo + Company Name --------
    company_container = tk.Frame(top_frame, bg=PRIMARY_COLOR)
    company_container.place(relx=0.5, rely=0.45, anchor="center")  # moved higher (from 0.65 → 0.45)
    

    # Load logo image
    try:
        logo_img = Image.open("logo.png")   # <-- put your logo filename here
        logo_img = logo_img.resize((400, 400), Image.Resampling.LANCZOS)  # resize as needed
        logo_photo = ImageTk.PhotoImage(logo_img)

        logo_label = tk.Label(company_container, image=logo_photo, bg=PRIMARY_COLOR)
        logo_label.image = logo_photo  # keep reference
        logo_label.pack(pady=(0,0))   # increased spacing (was 10 → now 30)
    except Exception as e:
        print("Logo not found or error loading:", e)

    company_label = tk.Label(company_container,
    text=config["company"]["name"],
    font=tuple(config["fonts"]["company_name"]),
    fg=config["company"]["name_color"],
    bg=PRIMARY_COLOR
    )
    company_label.pack()

    tagline_label = tk.Label(company_container,
        text=config["company"]["tagline"],
        font=tuple(config["fonts"]["company_tagline"]),
        fg=config["company"]["tagline_color"],
        bg=PRIMARY_COLOR
    )
    tagline_label.pack(pady=(10,0))




    # -------- Lower Half: Login Form --------
    login_frame = tk.Frame(bottom_frame, bg=config["colors"]["background"])
    login_frame.place(relx=0.5, rely=0.5, anchor="center")  # center in lower half

    username_var = tk.StringVar()
    password_var = tk.StringVar()

    header_lbl = tk.Label(
        login_frame,
        text=config["messages"]["login"]["header_text"],
        font=("Arial", 26, "bold"),
        fg=PRIMARY_COLOR,
        bg=config["colors"]["background"]
    )
    header_lbl.pack(pady=20)

    username_label = tk.Label(login_frame, text=config["messages"]["login"]["username_label"], font=("Arial", 18), bg=config["colors"]["background"])
    username_label.pack(pady=(10,0))
    username_entry = tk.Entry(login_frame, textvariable=username_var, font=("Arial", 18), width=30)
    username_entry.pack(pady=(0,10))

    password_label = tk.Label(login_frame, text=config["messages"]["login"]["password_label"], font=("Arial", 18), bg=config["colors"]["background"])
    password_label.pack(pady=(10,0))
    password_entry = tk.Entry(login_frame, textvariable=password_var, show="*", font=("Arial", 18), width=30)
    password_entry.pack(pady=(0,10))

    # --- Updated try_login function ---
    def try_login():
        username = username_var.get().strip()
        password = password_var.get().strip()

        if not username or not password:
            messagebox.showwarning(
                config["messages"]["login"]["title"],
                config["messages"]["login"]["empty_fields_warning"]
            )
            return

        cursor.execute("SELECT password FROM users WHERE username=?", (username,))
        row = cursor.fetchone()

        if not row:
            messagebox.showerror(
                config["messages"]["login"]["title"],
                config["messages"]["login"]["user_not_found"]
            )
            return

        stored_password = row[0]

        if password != stored_password:
            messagebox.showerror(
                config["messages"]["login"]["title"],
                config["messages"]["login"]["incorrect_password"]
            )
            return

        # Save session with random hashed password
        save_session(username, password)
        show_main_menu()

    # ---------- Logout function ----------
    def logout():
        clear_session()  # clears session.json contents
        show_login_form()

    login_btn = tk.Button(
        login_frame,
        text=config["messages"]["login"]["login_button_text"],
        bg=config["colors"]["login_button_bg"],
        fg=config["colors"]["login_button_fg"],
        font=("Arial", 18, "bold"),
        width=20,
        height=2,
        command=try_login
    )
    login_btn.pack(pady=15)

    exit_btn = tk.Button(
        login_frame,
        text=config["messages"]["login"]["exit_button_text"],
        bg=config["colors"]["login_exit_button_bg"],
        fg=config["colors"]["login_exit_button_fg"],
        font=("Arial", 18, "bold"),
        width=20,
        height=2,
        command=root.quit
    )
    exit_btn.pack(pady=5)

    username_entry.focus_set()


# ---------- Main Menu ----------
def show_main_menu():
    root.attributes('-fullscreen', True)
    root.title(config["main_menu"]["title"])

    for widget in root.winfo_children():
        widget.destroy()

    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()

    # -------- Top Half: Logo + Company Name --------
    top_frame = tk.Frame(root, bg=PRIMARY_COLOR, height=screen_h//2)
    top_frame.pack(side="top", fill="both")

    company_container = tk.Frame(top_frame, bg=PRIMARY_COLOR)
    company_container.place(relx=0.5, rely=0.45, anchor="center")

    # Logo
    try:
        logo_img = Image.open("logo.png")
        logo_img = logo_img.resize((400, 400), Image.Resampling.LANCZOS)
        logo_photo = ImageTk.PhotoImage(logo_img)

        logo_label = tk.Label(company_container, image=logo_photo, bg=PRIMARY_COLOR)
        logo_label.image = logo_photo
        logo_label.pack(pady=(0, 0))
    except Exception as e:
        print("Logo not found:", e)

    # Company Name
    company_label = tk.Label(
        company_container,
        text=config["company"]["name"],
        font=tuple(config["fonts"]["company_name"]),
        fg=config["company"]["name_color"],
        bg=PRIMARY_COLOR
    )
    company_label.pack()

    # Tagline
    tagline_label = tk.Label(
        company_container,
        text=config["company"]["tagline"],
        font=tuple(config["fonts"]["company_tagline"]),
        fg=config["company"]["tagline_color"],
        bg=PRIMARY_COLOR
    )
    tagline_label.pack(pady=(10, 0))

    # -------- Bottom Half: Buttons --------
    bottom_frame = tk.Frame(root, bg=config["colors"]["background"], height=screen_h//2)
    bottom_frame.pack(side="bottom", fill="both")

    btn_container = tk.Frame(bottom_frame, bg=config["colors"]["background"])
    btn_container.place(relx=0.5, rely=0.5, anchor="center")

    # --- Button style (manual size + spacing) ---
    btn_width = 20   # smaller = narrower, bigger = wider
    btn_height = 3
    btn_font = ("Arial", 18, "bold")
    btn_padx = 25    # space between buttons (left-right)
    btn_pady = 5

    def open_dashboard(page_func):
        for widget in root.winfo_children():
            widget.destroy()
        root.title(config["window_title"])
        root.attributes('-fullscreen', True)
        setup_dashboard()
        page_func()

    # ----- Main Row (5 buttons side by side) -----
    top_btn_frame = tk.Frame(btn_container, bg=config["colors"]["background"])
    top_btn_frame.pack(pady=30)

    buttons = [
        ("Delivery", show_delivery_page),
        ("POS", show_pos_page),
        ("Inventory Management", show_inventory_page),
        ("List of Inventory", show_list_inventory_page),
        ("Inventory History", show_inventory_history_page)
    ]

    for col, (text, func) in enumerate(buttons):
        btn = tk.Button(top_btn_frame, text=text,
                        font=btn_font, width=btn_width, height=btn_height,
                        bg=PRIMARY_COLOR, fg="white",
                        activebackground=ACCENT_COLOR, activeforeground="white",
                        command=lambda f=func: open_dashboard(f))
        btn.grid(row=0, column=col, padx=btn_padx, pady=btn_pady)

    # ----- Bottom Row (Logout + Exit) -----
    bottom_btn_frame = tk.Frame(btn_container, bg=config["colors"]["background"])
    bottom_btn_frame.pack(pady=40)

    tk.Button(bottom_btn_frame, text="Logout",
              font=btn_font, width=btn_width, height=btn_height,
              bg=config["colors"]["exit_button_bg"], fg="white",
              activebackground=config["colors"]["exit_button_active_bg"], activeforeground="white",
              command=lambda: [clear_session(), show_login_form()]).grid(row=0, column=0, padx=40)

    tk.Button(bottom_btn_frame, text="Exit",
              font=btn_font, width=btn_width, height=btn_height,
              bg=config["colors"]["exit_button_bg"], fg="white",
              activebackground=config["colors"]["exit_button_active_bg"], activeforeground="white",
              command=root.quit).grid(row=0, column=1, padx=40)





# ---------- Header, Sidebar, Main Area ----------
header = None
header_label = None
sidebar = None
main_area = None
back_button = None

def back_to_main_menu():
    for widget in root.winfo_children():
        widget.destroy()
    show_main_menu()



def setup_dashboard():
    global header, header_label, sidebar, main_area, back_button

    # ---- Header ----
    header = tk.Frame(root, bg=PRIMARY_COLOR, height=180)
    header.pack(side="top", fill="x")

    # Left logo
    try:
        logo_img = Image.open("logo.png")
        logo_img = logo_img.resize((180, 180), Image.Resampling.LANCZOS)
        logo_photo = ImageTk.PhotoImage(logo_img)

        logo_label = tk.Label(header, image=logo_photo, bg=PRIMARY_COLOR)
        logo_label.image = logo_photo
        logo_label.pack(side="left", padx=80, pady=20)
    except Exception as e:
        print("Logo not found:", e)

    # Center company name + tagline
    center_frame = tk.Frame(header, bg=PRIMARY_COLOR)
    center_frame.place(relx=0.5, rely=0.5, anchor="center")  # center in header

    company_label = tk.Label(center_frame,
                            text=config["company"]["name"],
                            font=tuple(config["fonts"]["company_name"]),
                            fg=config["company"]["name_color"],
                            bg=PRIMARY_COLOR)
    company_label.pack()

    tagline_label = tk.Label(center_frame,
                            text=config["company"]["tagline"],
                            font=tuple(config["fonts"]["company_tagline"]),
                            fg=config["company"]["tagline_color"],
                            bg=PRIMARY_COLOR)
    tagline_label.pack()


    # Page title label (dynamic, below company name + tagline)
    global header_label
    header_label = tk.Label(header, text="", fg=TEXT_COLOR, bg=PRIMARY_COLOR,
                            font=("Arial", 0, "bold"))
    header_label.pack(side="bottom", pady=(0,10))




    # ---- Sidebar ----
    sidebar = tk.Frame(root, bg=SECONDARY_COLOR, width=300)  # ⬅️ sidebar container
    sidebar.pack(side="left", fill="y")

    main_area = tk.Frame(root, bg=config["colors"]["background"])
    main_area.pack(side="right", expand=True, fill="both", padx=20, pady=20)

    def create_sidebar_button(text, command):
        return tk.Button(
            sidebar,
            text=text,
            width=25,                  # ⬅️ smaller width
            height=4,                  # ⬅️ smaller height
            bg=PRIMARY_COLOR,
            fg="white",
            font=("Arial", 14, "bold"),  # ⬅️ smaller font
            bd=0,
            anchor="w",                 # ⬅️ align text to left
            justify="left",             # ⬅️ ensure multi-line aligns left too
            padx=15,                    # ⬅️ add padding from the left edge
            activebackground=ACCENT_COLOR,
            activeforeground="white",
            command=command
        )

    # Clear old sidebar buttons before adding new ones
    for widget in sidebar.winfo_children():
        widget.destroy()

    # Sidebar Buttons (aligned left now)
    create_sidebar_button("Delivery", show_delivery_page).pack(pady=12, fill="x")
    create_sidebar_button(config["dashboard"]["sidebar_buttons"]["pos"], show_pos_page).pack(pady=12, fill="x")
    create_sidebar_button(config["dashboard"]["sidebar_buttons"]["manage_inventory"], show_inventory_page).pack(pady=12, fill="x")
    create_sidebar_button(config["dashboard"]["sidebar_buttons"]["list_inventory"], show_list_inventory_page).pack(pady=12, fill="x")
    create_sidebar_button("Inventory History", show_inventory_history_page).pack(pady=12, fill="x")


    # ---- Back button in lower-left (unchanged) ----
    # ---- Back button in lower-left (unchanged except size/font) ----
    btn_cfg = config["dashboard"]["back_button"]

    back_button = tk.Button(
        root,
        text=config["dashboard"]["back_button_text"],
        font=("Arial", 14, "bold"),   # ⬅️ smaller text size
        bg=btn_cfg["bg"],
        fg=btn_cfg["fg"],
        width=23,                     # ⬅️ adjust width
        height=2,                     # ⬅️ adjust height
        command=back_to_main_menu
    )
    back_button.place(
        relx=btn_cfg["position"]["relx"],
        rely=btn_cfg["position"]["rely"],
        anchor=btn_cfg["position"]["anchor"]
    )  # ⬅️ bottom-left corner




# ---------- Validation ----------
def validate_letters_only(action, index, value_if_allowed,
                          prior_value, text, validation_type, trigger_type, widget_name):
    if text == "":
        return True
    elif re.match("^[A-Za-z ]+$", text):
        return True
    else:
        return False

def validate_digits_only(action, index, value_if_allowed,
                         prior_value, text, validation_type, trigger_type, widget_name):
    if text == "":
        return True
    elif text.isdigit():
        return True
    else:
        return False

# ---------- Utility ----------
def clear_main_area():
    for widget in main_area.winfo_children():
        widget.destroy()



# ---------- Inventory Page ----------
def show_inventory_page():
    clear_main_area()
    header_label.config(text=config["pages"]["manage_inventory"]["header"])

    global entries, editing_index, form_frame, category_var, category_combo, cancel_btn
    editing_index = None

    # --- Filter/Search Row ---
    filter_frame = tk.Frame(main_area, bg=config["colors"]["background"])
    filter_frame.pack(fill="x", pady=5)

    # ⬅️ New header text at left
    header_txt = tk.Label(
        filter_frame,
        text="Inventory Management",
        font=("Arial", 30, "bold"),
        fg=PRIMARY_COLOR,
        bg=config["colors"]["background"]
    )
    header_txt.pack(side="left", padx=(10, 30))

    # Search box
    tk.Label(
        filter_frame,
        text=config["pages"]["manage_inventory"]["search_label"],
        bg=config["colors"]["background"],
        font=FONT_NORMAL
    ).pack(side="left", padx=(10,5))

    search_var = tk.StringVar()
    search_entry = tk.Entry(
        filter_frame,
        textvariable=search_var,
        width=30,
        font=FONT_NORMAL
    )
    search_entry.pack(side="left", padx=(0,15))

    # Filter category
    tk.Label(
        filter_frame,
        text=config["pages"]["manage_inventory"]["filter_category_label"],
        bg=config["colors"]["background"],
        font=FONT_NORMAL
    ).pack(side="left", padx=(5,5))

    filter_category_var = tk.StringVar()
    filter_category_combo = ttk.Combobox(
        filter_frame,
        textvariable=filter_category_var,
        values=["All"] + categories,
        state="readonly",
        width=25,
        font=("Arial", 14)
    )
    filter_category_combo.current(0)
    filter_category_combo.pack(side="left", padx=(0,10))




    form_frame = tk.LabelFrame(main_area, text=config["pages"]["manage_inventory"]["form_title"],
                               font=FONT_NORMAL, padx=10, pady=10, bg="white")
    form_frame.pack(fill="x", pady=10)

    labels = config["pages"]["manage_inventory"]["form_labels"]
    entries = {}

    vcmd_letters = (root.register(validate_letters_only), "%d", "%i", "%P", "%s", "%S", "%v", "%V", "%W")
    vcmd_digits = (root.register(validate_digits_only), "%d", "%i", "%P", "%s", "%S", "%v", "%V", "%W")

    for i, label in enumerate(labels):
        tk.Label(form_frame, text=label, font=FONT_NORMAL, bg="white").grid(row=i, column=0, padx=5, pady=5, sticky="w")
        key = label.lower().replace(" ", "_")


        if label == config["pages"]["manage_inventory"]["category_label"]:
            category_var = tk.StringVar()
            category_combo = ttk.Combobox(
                form_frame,
                textvariable=category_var,
                values=categories,
                state="readonly",
                width=30,
                font=("Arial", 14)
            )
            category_combo.current(0)
            category_combo.grid(row=i, column=1, padx=5, pady=5, sticky="w")
            entries["category"] = category_var

            # Add Category button
            add_cat_btn = tk.Button(
                form_frame,
                text=config["pages"]["manage_inventory"]["add_category_button_text"],
                font=("Arial", 12, "bold"),
                bg=ACCENT_COLOR,
                fg="white",
                command=add_category
            )
            add_cat_btn.grid(row=i, column=2, padx=25, pady=(5, 2), sticky="w")

            # Remove Category button (under Add Category)
            remove_cat_btn = tk.Button(
                form_frame,
                text=config["pages"]["manage_inventory"]["remove_category_button_text"],
                font=("Arial", 12, "bold"),
                bg="red",
                fg="white",
                command=remove_category
            )
            remove_cat_btn.grid(row=i+1, column=2, padx=10, pady=(2,5), sticky="w")


        elif label == config["pages"]["manage_inventory"]["product_name_label"]:
            entry = tk.Entry(form_frame, width=40, validate="key", validatecommand=vcmd_letters)
            entry.grid(row=i, column=1, padx=5, pady=5)
            entries[key] = entry

        elif label in (config["pages"]["manage_inventory"]["price_label"], config["pages"]["manage_inventory"]["quantity_label"]):
            entry = tk.Entry(form_frame, width=40, validate="key", validatecommand=vcmd_digits)
            entry.grid(row=i, column=1, padx=5, pady=5)
            entries[key] = entry
        else:
            entry = tk.Entry(form_frame, width=40)
            entry.grid(row=i, column=1, padx=5, pady=5)
            entries[key] = entry

    # ---------- Form Buttons (Save / Cancel) ----------
    button_frame = tk.Frame(form_frame, bg="white")
    button_frame.grid(row=len(labels), column=0, columnspan=4, pady=10, sticky="w")  # left-align the frame

    save_btn = tk.Button(
        button_frame,
        text=config["pages"]["manage_inventory"]["save_button_text"],
        bg=ACCENT_COLOR,
        fg="white",
        font=("Arial", 15, "bold"),
        width=9,
        command=lambda: add_or_update_item()
    )
    save_btn.pack(side="left", padx=5)  # left-align the button

    cancel_btn = tk.Button(
        button_frame,
        text=config["pages"]["manage_inventory"]["cancel_button_text"],
        bg="gray",
        fg="white",
        font=("Arial", 15, "bold"),
        width=9,
        command=lambda: cancel_edit()
    )
    cancel_btn.pack(side="left", padx=5)  # left-align the button




    # ---- Table ----
    # ---- Table with Scrollbars ----
    table_frame = tk.LabelFrame(main_area, text=config["pages"]["manage_inventory"]["table_title"],
                                font=FONT_NORMAL, bg="white")
    table_frame.pack(fill="both", expand=True, pady=10)

    # Create the table
    inventory_table = ttk.Treeview(
        table_frame,
        columns=("Category", "Barcode", "Product Name", "Price", "Receipt #", "Quantity", "Actual Quantity", "DateTime"),
        show="headings",
        selectmode="extended"
    )

    # Style
    row_font = tkFont.Font(family="Arial", size=14)
    heading_font = tkFont.Font(family="Arial", size=16, weight="bold")
    # Style for Treeview
    style = ttk.Style()
    style.configure("Treeview", font=row_font)  # row font
    style.configure("Treeview.Heading", font=("Arial", 16, "bold"))  # heading font bold & larger


    # Column headings and widths
    columns_widths = {
        "Category": 140,
        "Barcode": 180,
        "Product Name": 220,
        "Price": 120,
        "Receipt #": 140,
        "Quantity": 120,
        "Actual Quantity": 140,
        "DateTime": 180
    }

    for col in inventory_table["columns"]:
        inventory_table.heading(col, text=col, anchor="center")
        inventory_table.column(col, width=columns_widths.get(col, 140), anchor="center", stretch=True)

    # Scrollbars
    scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=inventory_table.yview)
    scroll_y.pack(side="right", fill="y")

    scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=inventory_table.xview)
    scroll_x.pack(side="bottom", fill="x")

    inventory_table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
    inventory_table.pack(fill="both", expand=True)


    # Modify refresh_inventory_table
    def refresh_inventory_table(search_text="", filter_cat="All"):
        inventory_table.delete(*inventory_table.get_children())
        for item in inventory_data:
            if (search_text.lower() in item["product_name"].lower() or search_text.lower() in item["barcode"].lower()) and (filter_cat == "All" or item["category"] == filter_cat):
                receipt_no = ""

                # Actual Quantity: now replace verify_quantity
                actual_qty = item.get("actual_quantity", item.get("quantity", 0))

                inventory_table.insert("", "end", values=(
                    item["category"],
                    item["barcode"],
                    item["product_name"],
                    item["price"],
                    receipt_no,
                    item["quantity"],
                    actual_qty,
                    item["datetime"]
                ))

    # --- Add/Update item function ---
    def add_or_update_item(event=None):
        global editing_index
        barcode = entries["barcode"].get().strip()

        if not barcode:
            messagebox.showwarning(config["messages"]["missing_info_title"],
                                config["messages"]["barcode_empty"])
            return

        # Auto-increment Actual Quantity if barcode exists
        for i, item in enumerate(inventory_data):
            if item["barcode"] == barcode and editing_index is None:
                inventory_data[i]["actual_quantity"] = item.get("actual_quantity", 0) + 1
                refresh_inventory_table(search_var.get(), filter_category_var.get())
                clear_form()
                entries["barcode"].focus_set()
                return

        # New item
        data = {k: (v.get() if isinstance(v, tk.StringVar) else v.get().strip())
                for k, v in entries.items()}
        data["datetime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        data["actual_quantity"] = data.get("quantity", 0)  # Set actual_quantity initially

        if any(val == "" for key, val in data.items() if key not in ["datetime", "actual_quantity"]):
            messagebox.showwarning(config["messages"]["missing_info_title"],
                                config["messages"]["fill_all_fields"])
            return

        if editing_index is not None:
            # Update existing
            actual_qty = int(data.get("actual_quantity", data.get("quantity", 0)))
            data["actual_quantity"] = actual_qty  # update in memory
            inventory_data[editing_index]["actual_quantity"] = actual_qty  # update in memory
            
            cursor.execute("""
                UPDATE inventory
                SET category=?, product_name=?, price=?, quantity=?, actual_quantity=?, datetime=?
                WHERE barcode=?
            """, (
                data["category"], data["product_name"], data["price"],
                data["quantity"], actual_qty, data["datetime"], data["barcode"]
            ))

            inventory_data[editing_index] = data
            editing_index = None
            cancel_btn.config(state="disabled")
        else:
            # Add new
            cursor.execute("""
                INSERT INTO inventory (category, barcode, product_name, price, quantity, datetime)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (data["category"], data["barcode"], data["product_name"],
                data["price"], data["quantity"], data["datetime"]))
            inventory_data.append(data)

            log_activity(f"Added new item '{data['product_name']}' (Barcode: {data['barcode']}) with quantity {data['quantity']}.")
            log_activity(f"Updated item '{data['product_name']}' (Barcode: {data['barcode']}).")
            

        conn.commit()
        refresh_inventory_table(search_var.get(), filter_category_var.get())
        clear_form()
        entries["barcode"].focus_set()



    def clear_form():
        for widget in form_frame.winfo_children():
            if isinstance(widget, tk.Entry):
                widget.delete(0, tk.END)
        category_combo.current(0)
        # cancel_btn.config(state="disabled")  <- REMOVE THIS
        global editing_index
        editing_index = None


    def cancel_edit():
        clear_form()

    def remove_selected_item():
        selected_items = inventory_table.selection()
        if not selected_items:
            messagebox.showwarning("Warning", "No item selected to remove.")
            return

        confirm = messagebox.askyesno("Confirm", f"Remove {len(selected_items)} selected item(s)?")
        if not confirm:
            return

        for sel in selected_items:
            values = inventory_table.item(sel, "values")
            barcode = values[1]  # Barcode is column index 1
            # Remove from inventory_data
            inventory_data[:] = [item for item in inventory_data if item["barcode"] != barcode]
            # Remove from DB
            cursor.execute("DELETE FROM inventory WHERE barcode = ?", (barcode,))
        
        conn.commit()
        refresh_inventory_table(search_var.get(), filter_category_var.get())
        messagebox.showinfo("Success", f"{len(selected_items)} item(s) removed successfully.")

        log_activity(f"Removed item with Barcode {barcode}.")



    def edit_selected_item():
        global editing_index
        selected = inventory_table.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select an item to edit.")
            return

        # Get selected row values
        selected_item = inventory_table.item(selected[0])
        selected_values = selected_item['values']

        if not selected_values:
            return

        selected_barcode = selected_values[1]  # Barcode column index (adjust if needed)

        # Find the item in full inventory_data (not just filtered view)
        for idx, item in enumerate(inventory_data):
            if str(item.get("barcode", "")) == str(selected_barcode):
                editing_index = idx
                # Populate form fields directly
                entries["category"].set(item.get("category", ""))
                entries["barcode"].delete(0, tk.END)
                entries["barcode"].insert(0, item.get("barcode", ""))
                entries["product_name"].delete(0, tk.END)
                entries["product_name"].insert(0, item.get("product_name", ""))
                entries["price"].delete(0, tk.END)
                entries["price"].insert(0, item.get("price", ""))
                entries["quantity"].delete(0, tk.END)
                entries["quantity"].insert(0, item.get("quantity", ""))
                cancel_btn.config(state="normal")
                break

        log_activity(f"Editing item '{item['product_name']}' (Barcode: {item['barcode']}).")
 


    # ---- Buttons under table (bottom-left) ----
    button_frame = tk.Frame(main_area, bg=config["colors"]["background"])
    button_frame.pack(fill="x", pady=10)

    edit_btn = tk.Button(
        button_frame,
        text=config["pages"]["manage_inventory"]["edit_button_text"],
        command=edit_selected_item,
        bg=PRIMARY_COLOR,
        fg="white",
        font=("Arial", 12, "bold"),  # Adjusted font size
        width=15,                    # Adjusted width
        height=2                     # Adjusted height
    )
    edit_btn.pack(side="left", padx=10)

    remove_btn = tk.Button(
        button_frame,
        text=config["pages"]["manage_inventory"]["remove_button_text"],
        command=remove_selected_item,
        bg=config["colors"]["exit_button_bg"],
        fg="white",
        font=("Arial", 12, "bold"),  # Adjusted font size
        width=15,                    # Adjusted width
        height=2                     # Adjusted height
    )
    remove_btn.pack(side="left", padx=10)

    # --- Select/Unselect toggle ---
    def toggle_select_all():
        all_items = inventory_table.get_children()
        if len(inventory_table.selection()) == len(all_items):
            # Unselect all
            inventory_table.selection_remove(all_items)
            select_all_btn.config(text="Select All")
        else:
            # Select all
            inventory_table.selection_set(all_items)
            select_all_btn.config(text="Unselect All")


    def log_inventory_action(action_text):
        """Append a readable sentence to inventory_history.json."""
        filename = "inventory_history.json"
        try:
            with open(filename, "r") as f:
                logs = json.load(f)
        except:
            logs = []
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logs.append(f"{timestamp} | {action_text}")
        with open(filename, "w") as f:
            json.dump(logs, f, indent=4)





    select_all_btn = tk.Button(
        button_frame,
        text="Select All",
        command=toggle_select_all,
        bg=ACCENT_COLOR,
        fg="white",
        font=("Arial", 12, "bold"),  # Adjusted font size
        width=15,                    # Adjusted width
        height=2                     # Adjusted height
    )
    select_all_btn.pack(side="left", padx=10)





    # Search and filter trace
    search_var.trace_add("write", lambda *args: refresh_inventory_table(search_var.get(), filter_category_var.get()))
    filter_category_var.trace_add("write", lambda *args: refresh_inventory_table(search_var.get(), filter_category_var.get()))

    entries["barcode"].bind("<Return>", add_or_update_item)

    refresh_inventory_table()
    entries["barcode"].focus_set()

def add_category():
    global categories, category_combo

    def save_category():
        new_cat = entry.get().strip()
        if new_cat == "":
            messagebox.showwarning(config["messages"]["invalid_input_title"], config["messages"]["empty_category"])
            return
        if new_cat in categories:
            messagebox.showwarning(config["messages"]["duplicate_title"],
                                   f"{config['categories']['duplicate_msg_prefix']} '{new_cat}' {config['categories']['duplicate_msg_suffix']}")
            return
        categories.append(new_cat)
        category_combo['values'] = categories
        category_combo.set(new_cat)
        top.destroy()

    # Create a bigger, more readable window
    top = tk.Toplevel()
    top.title(config["categories"]["add_title"])
    window_width, window_height = 400, 200

    # Center window
    screen_width = top.winfo_screenwidth()
    screen_height = top.winfo_screenheight()
    x = int((screen_width / 2) - (window_width / 2))
    y = int((screen_height / 2) - (window_height / 2))
    top.geometry(f"{window_width}x{window_height}+{x}+{y}")

    top.grab_set()  # modal

    label = tk.Label(top, text=config["categories"]["add_prompt"], font=("Arial", 14))
    label.pack(pady=15)

    entry = tk.Entry(top, font=("Arial", 14), width=25)
    entry.pack(pady=10)

    btn_frame = tk.Frame(top)
    btn_frame.pack(pady=15)

    save_btn = tk.Button(btn_frame, text="Save", command=save_category, font=("Arial", 12), width=10)
    save_btn.pack(side="left", padx=10)

    cancel_btn = tk.Button(btn_frame, text="Cancel", command=top.destroy, font=("Arial", 12), width=10)
    cancel_btn.pack(side="right", padx=10)

    entry.focus_set()


def remove_category():
    global categories, category_combo
    if len(categories) == 0:
        messagebox.showinfo(config["messages"]["no_categories_title"], config["messages"]["no_categories_msg"])
        return
    to_remove = category_combo.get()
    if to_remove in categories:
        confirm = messagebox.askyesno(config["categories"]["remove_confirm_title"], f"{config['categories']['remove_confirm_msg']} '{to_remove}'?")
        if confirm:
            categories.remove(to_remove)
            category_combo['values'] = categories
            if categories:
                category_combo.set(categories[0])
            else:
                category_combo.set("")
    else:
        messagebox.showwarning(config["messages"]["not_found_title"], config["messages"]["not_found_msg"])












    



# ---------- Inventory List Page ----------
# ---------- Inventory List Page ----------
categories_visible = False  # <-- global toggle state

def show_list_inventory_page():
    global categories_visible

    # reset categories to hidden when entering
    categories_visible = False
    active_category = None  # <-- currently selected category

    clear_main_area()
    header_label.config(text=config["pages"]["list_inventory"]["header"])

    container = tk.Frame(main_area, bg=config["colors"]["background"])
    container.pack(fill="both", expand=True)

    # --- Page Header ---
    page_header = tk.Label(
        container, text="List of Inventory", font=("Arial", 28, "bold"),
        fg=PRIMARY_COLOR, bg=config["colors"]["background"]
    )
    page_header.pack(side="top", anchor="nw", padx=10, pady=(10,5))

    # --- Search Bar ---
    search_var = tk.StringVar()

    search_frame = tk.Frame(container, bg=config["colors"]["background"])
    search_frame.pack(side="top", fill="x", padx=10, pady=(0, 10))

    tk.Label(search_frame, text="Search:", font=("Arial", 14, "bold"), bg=config["colors"]["background"]).pack(side="left")
    search_entry = tk.Entry(search_frame, font=("Arial", 14), textvariable=search_var, width=40)
    search_entry.pack(side="left", padx=5)

    # --- Search function ---
    def search_items(event=None):
        query = search_var.get().strip().lower()
        if not active_category:
            return  # do nothing if no category selected

        tree.delete(*tree.get_children())
        for item in inventory_data:
            if item["category"] == active_category and (query in item["product_name"].lower() or query in item["barcode"]):
                tree.insert("", "end", values=(
                    "",  # Company Name (blank)
                    item["category"],
                    item["barcode"],
                    "",  # Receipt Number (blank)
                    item["product_name"],
                    item["price"],
                    item.get("actual_quantity", item.get("quantity", 0)),  # show actual quantity
                    item["datetime"]
                ))

    search_entry.bind("<KeyRelease>", search_items)

    # --- Left frame for categories ---
    category_frame = tk.Frame(container, bg=config["colors"]["background"], width=180)

    folder_btn_style = {"font": ("Arial", 14, "bold"), "bg": "#e0f0ff", "fg": "black", "bd": 2, "relief": "raised"}

    # --- Category selection function ---
    def show_category_items(category):
        nonlocal active_category
        active_category = category  # remember selected category
        tree.delete(*tree.get_children())
        query = search_var.get().strip().lower()  # current search text
        for item in inventory_data:
            if item["category"] == category and (query in item["product_name"].lower() or query in item["barcode"]):
                tree.insert("", "end", values=(
                    "",  # Company Name (blank)
                    item["category"],
                    item["barcode"],
                    "",  # Receipt Number (blank)
                    item["product_name"],
                    item["price"],
                    item.get("actual_quantity", item.get("quantity", 0)),  # show actual quantity
                    item["datetime"]
                ))

    # --- Create category buttons ---
    for category in categories:
        btn_text = f"📁 {category}"
        tk.Button(category_frame, text=btn_text,
                command=lambda c=category: show_category_items(c),
                **folder_btn_style).pack(fill="x", pady=5)

    # --- Treeview on the right ---
    # --- Treeview on the right with Scrollbar ---
    tree_frame = tk.Frame(container, bg=config["colors"]["background"])
    tree_frame.pack(side="right", fill="both", expand=True, padx=(5, 10), pady=10)

    tree_columns = ("Company", "Category", "Barcode", "Receipt #", "Product Name", "Price", "Quantity", "DateTime")
    tree = ttk.Treeview(tree_frame, columns=tree_columns, show="headings")

    # Style
    style = ttk.Style()
    style.configure("Inventory.Treeview", font=("Arial", 12))
    style.configure("Inventory.Treeview.Heading", font=("Arial", 16, "bold"))
    tree.configure(style="Inventory.Treeview")

    # Configure headings
    for col in tree_columns:
        tree.heading(col, text=col)
        tree.column(col, width=140, anchor="center")

    # Add vertical scrollbar
    vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y")

    # Pack Treeview
    tree.pack(side="left", fill="both", expand=True)


    # --- Toggle categories button ---
    def toggle_categories():
        nonlocal category_frame
        global categories_visible
        if categories_visible:
            category_frame.pack_forget()
            categories_visible = False
        else:
            category_frame.pack(side="left", fill="y", padx=(10,5), pady=10)
            categories_visible = True

    toggle_btn = tk.Button(container, text="📂 Categories",
                        command=toggle_categories,
                        font=("Arial", 16, "bold"), bg="#d0e4ff", fg="black", bd=2, relief="raised")
    toggle_btn.pack(side="top", anchor="nw", padx=10, pady=5)







# ---------- POS Page ----------
# ---------- POS Page ----------
def show_pos_page():
    clear_main_area()

    # --- Header Frame ---
    header_frame = tk.Frame(main_area, bg=config["colors"]["background"])
    header_frame.pack(fill="x", pady=(10, 5))

    header_txt = tk.Label(
        header_frame,
        text="POS",
        font=("Arial", 30, "bold"),
        fg=PRIMARY_COLOR,
        bg=config["colors"]["background"]
    )
    header_txt.pack(side="left", padx=(10, 30))
    header_label.config(text=config["pages"]["pos"]["header"])

    # --- Load scan history from JSON ---
    global scan_history
    scan_history = []
    try:
        with open("scan_history.json", "r") as f:
            scan_history = json.load(f)
    except Exception:
        scan_history = []

    # --- Input Frame (barcode + quantity) ---
    input_frame = tk.Frame(main_area, bg=config["colors"]["background"])
    input_frame.pack(anchor="w", padx=20, pady=(10, 10))  # aligned left

    # Barcode row
    barcode_label = tk.Label(
        input_frame,
        text=config["pages"]["pos"]["scan_barcode_label"],
        font=FONT_NORMAL,
        bg=config["colors"]["background"]
    )
    barcode_label.grid(row=0, column=0, sticky="w", padx=(0, 10))

    barcode_entry = tk.Entry(input_frame, font=FONT_NORMAL, width=30)
    barcode_entry.grid(row=0, column=1, sticky="w")
    barcode_entry.focus_set()

    # Quantity row
    qty_reduce_label = tk.Label(
        input_frame,
        text="Quantity to reduce per scan:",
        font=FONT_NORMAL,
        bg=config["colors"]["background"]
    )
    qty_reduce_label.grid(row=1, column=0, sticky="w", padx=(0, 10), pady=(5, 0))

    qty_reduce_var = tk.IntVar(value=1)
    qty_reduce_spin = tk.Spinbox(
        input_frame,
        from_=1,
        to=100,
        width=5,
        font=FONT_NORMAL,
        textvariable=qty_reduce_var,
        justify="center"
    )
    qty_reduce_spin.grid(row=1, column=1, sticky="w", pady=(5, 0))

    # Info label
    history_info_label = tk.Label(main_area, text="", font=FONT_NORMAL, bg=config["colors"]["background"])
    history_info_label.pack(pady=(0, 5), anchor="w", padx=20)

    # --- Treeview ---
    # --- Treeview with Scrollbars ---
    tree_frame = tk.Frame(main_area)
    tree_frame.pack(fill="both", expand=True, padx=10, pady=10)

    columns = ("Category", "Barcode", "Product Name", "Price", "Remaining Stock", "DateTime")
    tree = ttk.Treeview(tree_frame, columns=columns, show="headings")

    # Style
    style = ttk.Style()
    style.configure("POS.Treeview", font=("Arial", 12))
    style.configure("POS.Treeview.Heading", font=("Arial", 16, "bold"))
    tree.configure(style="POS.Treeview")

    # Set column widths
    columns_widths = {
        "Category": 140,
        "Barcode": 180,
        "Product Name": 220,
        "Price": 120,
        "Remaining Stock": 140,
        "DateTime": 180
    }

    for col in columns:
        tree.heading(col, text=col, anchor="center")
        tree.column(col, width=columns_widths.get(col, 140), anchor="center", stretch=True)

    # Scrollbars
    scroll_y = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
    scroll_y.pack(side="right", fill="y")

    scroll_x = ttk.Scrollbar(tree_frame, orient="horizontal", command=tree.xview)
    scroll_x.pack(side="bottom", fill="x")

    tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
    tree.pack(fill="both", expand=True)


    # --- Refresh table ---
    def refresh_tree():
        tree.delete(*tree.get_children())
        total_scans = len(scan_history)
        history_info_label.config(text=f"Total scanned items: {total_scans}")

        for scan in scan_history:
            remaining_stock = scan.get("remaining_stock", scan.get("quantity", "N/A"))
            tree.insert("", "end", values=(
                scan["category"], scan["barcode"], scan["product_name"],
                scan["price"], remaining_stock, scan["datetime"]
            ))

    # --- Save scan history to JSON ---
    def save_scan_history():
        with open("scan_history.json", "w") as f:
            json.dump(scan_history, f, indent=4)

    # --- Scan barcode function ---
    def scan_barcode(event=None):
        barcode = barcode_entry.get().strip()
        if not barcode:
            return

        try:
            qty_to_reduce = int(qty_reduce_var.get())
            if qty_to_reduce < 1:
                qty_to_reduce = 1
        except ValueError:
            qty_to_reduce = 1

        # Find item in inventory
        item = next((i for i in inventory_data if i["barcode"] == barcode), None)
        if not item:
            messagebox.showwarning(config["messages"]["not_found_title"], config["messages"]["barcode_not_found"])
            barcode_entry.delete(0, tk.END)
            return

        idx = inventory_data.index(item)


        # Use actual_quantity instead of quantity
        # Get current actual_quantity (fallback to quantity if missing)
        current_actual_qty = int(item.get("actual_quantity", item.get("quantity", 0)))
        new_actual_qty = current_actual_qty - qty_to_reduce
        if new_actual_qty < 0:
            messagebox.showwarning(config["messages"]["not_enough_stock_title"], config["messages"]["not_enough_stock_msg"])
            barcode_entry.delete(0, tk.END)
            return

        # Record scan
        new_scan = dict(item)
        new_scan["datetime"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_scan["remaining_stock"] = new_actual_qty
        scan_history.append(new_scan)

        # Update actual_quantity in memory and database
        inventory_data[idx]["actual_quantity"] = new_actual_qty
        inventory_data[idx]["datetime"] = new_scan["datetime"]

        cursor.execute("""
            UPDATE inventory 
            SET actual_quantity=?, datetime=? 
            WHERE barcode=?
        """, (new_actual_qty, new_scan["datetime"], barcode))
        conn.commit()

        # Log in inventory history
        log_pos_action(
            f"Scanned '{item['product_name']}' (Barcode: {item['barcode']}) | Quantity reduced by {qty_to_reduce} | Remaining stock: {new_actual_qty}"
        )



        save_scan_history()
        refresh_tree()
        barcode_entry.delete(0, tk.END)
        barcode_entry.focus_set()

    # --- Clear scan history ---
    def clear_history():
        confirm = messagebox.askyesno("Clear History", "Are you sure you want to clear the scan history?")
        if confirm:
            scan_history.clear()
            save_scan_history()
            refresh_tree()

    barcode_entry.bind("<Return>", scan_barcode)

    clear_btn = tk.Button(
        main_area, text="Clear History",
        bg=config["colors"]["exit_button_bg"], fg="white",
        font=("Arial", 14, "bold"), width=15, height=2,
        command=clear_history
    )
    clear_btn.pack(pady=(5, 10), anchor="w", padx=20)

    # --- Initial refresh ---
    refresh_tree()



def log_pos_action(message):
    filename = "scan_history.json"  # this is your POS tab file
    # Load existing history
    try:
        with open(filename, "r") as f:
            logs = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        logs = []

    # Append new action as a sentence
    logs.append({"action": message, "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})

    # Save back
    with open(filename, "w") as f:
        json.dump(logs, f, indent=4)







# ---------- Delivery Page ----------
# ---------- Delivery Page ----------
def show_delivery_page():
    clear_main_area()

    # --- Page Header ---
    header_label = tk.Label(
        main_area,
        text="Delivery",
        font=("Arial", 30, "bold"),
        fg=PRIMARY_COLOR,
        bg=config["colors"]["background"],
        anchor="w"
    )
    header_label.pack(fill="x", padx=10, pady=(10, 5))

    # --- Search Frame ---
    search_frame = tk.Frame(main_area, bg=config["colors"]["background"])
    search_frame.pack(fill="x", padx=10, pady=(0, 10))

    tk.Label(search_frame, text="Search:", font=("Arial", 20), bg=config["colors"]["background"]).pack(side="left", padx=(0,5))
    search_var = tk.StringVar()
    search_entry = tk.Entry(search_frame, textvariable=search_var, font=("Arial", 15), width=40)
    search_entry.pack(side="left", padx=(0,5))

    # --- Form Frame ---
    form_frame = tk.LabelFrame(main_area, text="Delivery Details",
                               font=("Arial", 14, "bold"), padx=10, pady=10, bg="white")
    form_frame.pack(fill="x", pady=10)

    # --- Fields ---
    left_fields = {
        "Supplier Name": tk.StringVar(),
        "Supplier Address": tk.StringVar(),
        "VAT Number": tk.StringVar(),
        "Delivery Date & Time": tk.StringVar(),
        "Receipt Number": tk.StringVar()
    }

    right_fields = {
        "Sold To": tk.StringVar(),
        "TIN Number": tk.StringVar(),
        "Total Price": tk.StringVar(),
        "Received By": tk.StringVar(),
        "Date Received": tk.StringVar()
    }

    # --- Validation for numbers only (Total Price) ---
    def validate_number(new_value):
        if new_value == "":
            return True
        try:
            float(new_value)
            return True
        except ValueError:
            return False
    vcmd = main_area.register(validate_number)

    # --- Standard width for all input boxes ---
    ENTRY_WIDTH = 30

    # --- Layout left fields ---
    for i, (label, var) in enumerate(left_fields.items()):
        tk.Label(form_frame, text=label, font=("Arial", 15), bg="white").grid(row=i, column=0, padx=5, pady=5, sticky="w")
        if label == "Delivery Date & Time":
            dt_frame = tk.Frame(form_frame, bg="white")
            dt_frame.grid(row=i, column=1, padx=5, pady=5, sticky="w")

            date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
            hour_var = tk.StringVar(value=datetime.now().strftime("%I"))
            minute_var = tk.StringVar(value=datetime.now().strftime("%M"))
            ampm_var = tk.StringVar(value=datetime.now().strftime("%p"))

            tk.Entry(dt_frame, textvariable=date_var, width=12, font=("Arial", 14)).pack(side="left", padx=2)
            tk.Spinbox(dt_frame, from_=1, to=12, width=3, font=("Arial", 14), textvariable=hour_var, format="%02.0f").pack(side="left")
            tk.Label(dt_frame, text=":", font=("Arial", 14), bg="white").pack(side="left")
            tk.Spinbox(dt_frame, from_=0, to=59, width=3, font=("Arial", 14), textvariable=minute_var, format="%02.0f").pack(side="left")
            tk.OptionMenu(dt_frame, ampm_var, "AM", "PM").pack(side="left", padx=5)

            def set_now_delivery():
                now = datetime.now()
                date_var.set(now.strftime("%Y-%m-%d"))
                hour_var.set(now.strftime("%I"))
                minute_var.set(now.strftime("%M"))
                ampm_var.set(now.strftime("%p"))

            tk.Button(dt_frame, text="Now", font=("Arial", 12), command=set_now_delivery).pack(side="left", padx=5)

            def update_delivery_datetime():
                left_fields["Delivery Date & Time"].set(f"{date_var.get()} {hour_var.get()}:{minute_var.get()} {ampm_var.get()}")
        else:
            tk.Entry(form_frame, textvariable=var, font=("Arial", 14), width=ENTRY_WIDTH).grid(row=i, column=1, padx=5, pady=5, sticky="w")

    # --- Layout right fields ---
    for i, (label, var) in enumerate(right_fields.items()):
        tk.Label(form_frame, text=label, font=("Arial", 15), bg="white").grid(row=i, column=2, padx=20, pady=5, sticky="w")
        if label == "Date Received":
            date_received_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
            date_frame = tk.Frame(form_frame, bg="white")
            date_frame.grid(row=i, column=3, padx=5, pady=5, sticky="w")
            tk.Entry(date_frame, textvariable=date_received_var, font=("Arial", 14), width=ENTRY_WIDTH).pack(side="left")

            def set_now_received():
                date_received_var.set(datetime.now().strftime("%Y-%m-%d"))

            tk.Button(date_frame, text="Now", font=("Arial", 12), command=set_now_received).pack(side="left", padx=5)
            # Link variable to field
            right_fields["Date Received"] = date_received_var
        elif label == "Total Price":
            tk.Entry(form_frame, textvariable=var, font=("Arial", 14), width=ENTRY_WIDTH, validate="key", validatecommand=(vcmd, "%P")).grid(row=i, column=3, padx=5, pady=5, sticky="w")
        else:
            tk.Entry(form_frame, textvariable=var, font=("Arial", 14), width=ENTRY_WIDTH).grid(row=i, column=3, padx=5, pady=5, sticky="w")

    # --- Buttons ---
    button_frame = tk.Frame(form_frame, bg="white")
    button_frame.grid(row=max(len(left_fields), len(right_fields)), column=0, columnspan=4, pady=10, sticky="w")

    edit_mode = {"on": False, "receipt_number": None}

    def save_delivery():
        update_delivery_datetime()
        values = [
            left_fields["Supplier Name"].get().strip(),
            left_fields["Supplier Address"].get().strip(),
            left_fields["VAT Number"].get().strip(),
            left_fields["Delivery Date & Time"].get().strip(),
            left_fields["Receipt Number"].get().strip(),
            right_fields["Sold To"].get().strip(),
            right_fields["TIN Number"].get().strip(),
            right_fields["Total Price"].get().strip(),
            right_fields["Received By"].get().strip(),
            right_fields["Date Received"].get().strip()
        ]

        if any(v == "" for v in values):
            messagebox.showwarning("Missing Info", "Please fill all fields.")
            return

        if edit_mode["on"]:
            cursor.execute("""
                UPDATE delivery
                SET supplier_name=?, supplier_address=?, vat_number=?, delivery_datetime=?,
                    receipt_number=?, sold_to=?, tin_number=?, total_price=?, received_by=?, date_received=?
                WHERE receipt_number=?
            """, (*values, edit_mode["receipt_number"]))
            log_delivery_action(f"Edited delivery: Receipt #{values[4]} | Supplier: {values[0]} | Sold To: {values[5]} | Total Price: {values[7]}")
            edit_mode["on"] = False
            edit_mode["receipt_number"] = None
        else:
            cursor.execute("""
                INSERT INTO delivery (supplier_name, supplier_address, vat_number, delivery_datetime,
                    receipt_number, sold_to, tin_number, total_price, received_by, date_received)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, values)
            log_delivery_action(f"Added delivery: Receipt #{values[4]} | Supplier: {values[0]} | Sold To: {values[5]} | Total Price: {values[7]}")

        conn.commit()
        refresh_delivery_table()

        # Reset form
        for v in list(left_fields.values()) + list(right_fields.values()):
            v.set("")

    def cancel_delivery():
        for v in list(left_fields.values()) + list(right_fields.values()):
            v.set("")

    # Pack buttons to the left
    save_btn = tk.Button(button_frame, text="Save", bg=ACCENT_COLOR, fg="white",
                        font=("Arial", 14, "bold"), width=10, height=1, command=save_delivery)
    save_btn.pack(side="left", padx=(0,5))  # Left-align

    cancel_btn = tk.Button(button_frame, text="Cancel", bg="gray", fg="white",
                        font=("Arial", 14, "bold"), width=10, height=1, command=cancel_delivery)
    cancel_btn.pack(side="left", padx=(0,5))  # Left-align




    # --- Table ---
    table_frame = tk.LabelFrame(main_area, text="Delivery Records",
                                font=("Arial", 12, "bold"), bg="white")
    table_frame.pack(fill="both", expand=True, pady=10)

    # --- Create Treeview with columns ---
    delivery_table = ttk.Treeview(
        table_frame,
        columns=("Supplier Name", "Supplier Address", "VAT Number", "Delivery DateTime", "Receipt #",
                "Sold To", "TIN Number", "Total Price", "Received By", "Date Received"),
        show="headings"
    )

    style = ttk.Style()
    style.configure("Delivery.Treeview", font=("Arial", 11))
    style.configure("Delivery.Treeview.Heading", font=("Arial", 14, "bold"))
    delivery_table.configure(style="Delivery.Treeview")

    # --- Set custom widths for each column ---
    columns_widths = {
        "Supplier Name": 180,
        "Supplier Address": 220,
        "VAT Number": 140,
        "Delivery DateTime": 200,
        "Receipt #": 120,
        "Sold To": 160,
        "TIN Number": 140,
        "Total Price": 120,
        "Received By": 160,
        "Date Received": 160
    }

    for col in delivery_table["columns"]:
        delivery_table.heading(col, text=col, anchor="center")
        delivery_table.column(col, width=columns_widths.get(col, 140), anchor="center", stretch=True)

    # --- Add Scrollbars ---
    scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=delivery_table.yview)
    scroll_y.pack(side="right", fill="y")

    scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=delivery_table.xview)
    scroll_x.pack(side="bottom", fill="x")

    delivery_table.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
    delivery_table.pack(fill="both", expand=True, padx=5, pady=5)



    # --- Control Buttons ---
    control_frame = tk.Frame(main_area, bg="white")
    control_frame.pack(fill="x", pady=10)

    def edit_delivery():
        selected = delivery_table.selection()
        if not selected:
            messagebox.showwarning("Select Record", "Please select a delivery to edit.")
            return
        item = delivery_table.item(selected[0])["values"]

        # Load left fields
        for idx, key in enumerate(left_fields.keys()):
            if key == "Delivery Date & Time":
                # Split the datetime into date, hour, minute, AM/PM
                dt_str = item[idx]  # e.g., "2025-09-10 03:45 PM"
                try:
                    date_part, time_part, ampm_part = dt_str.split()
                    hour_part, minute_part = time_part.split(":")
                except ValueError:
                    date_part, hour_part, minute_part, ampm_part = datetime.now().strftime("%Y-%m-%d %I %M %p").split()
                date_var.set(date_part)
                hour_var.set(hour_part)
                minute_var.set(minute_part)
                ampm_var.set(ampm_part)
                left_fields[key].set(dt_str)
            else:
                left_fields[key].set(item[idx])

        # Load right fields
        for idx, key in enumerate(right_fields.keys()):
            if key == "Date Received":
                right_fields[key].set(item[idx + len(left_fields)])
            else:
                right_fields[key].set(item[idx + len(left_fields)])

        edit_mode["on"] = True
        edit_mode["receipt_number"] = item[4]  # original receipt number


    def remove_delivery():
        selected = delivery_table.selection()
        if not selected:
            messagebox.showwarning("Select Record", "Please select a delivery to remove.")
            return
        confirm = messagebox.askyesno("Confirm Remove", f"Are you sure you want to remove {len(selected)} record(s)?")
        if not confirm:
            return
        for sel in selected:
            item = delivery_table.item(sel)["values"]
            cursor.execute("DELETE FROM delivery WHERE receipt_number=?", (item[4],))
            log_delivery_action(f"Removed delivery: Receipt #{item[4]} | Supplier: {item[0]} | Sold To: {item[5]} | Total Price: {item[7]}")
        conn.commit()
        refresh_delivery_table()
        messagebox.showinfo("Success", f"{len(selected)} record(s) removed successfully!")

    def toggle_select_all():
        all_items = delivery_table.get_children()
        selected_items = delivery_table.selection()
        
        if len(selected_items) == len(all_items):
            delivery_table.selection_remove(all_items)
            select_all_btn.config(text="Select All")
        else:
            delivery_table.selection_set(all_items)
            select_all_btn.config(text="Unselect All")

    tk.Button(control_frame, text="Edit", bg="#4a90e2", fg="white", font=("Arial", 12, "bold"),
            width=14, height=2, command=edit_delivery).pack(side="left", padx=10)
    tk.Button(control_frame, text="Remove", bg="#e74c3c", fg="white", font=("Arial", 12, "bold"),
            width=14, height=2, command=remove_delivery).pack(side="left", padx=10)
    select_all_btn = tk.Button(control_frame, text="Select All", bg="#f39c12", fg="white", font=("Arial", 12, "bold"),
                            width=14, height=2, command=toggle_select_all)
    select_all_btn.pack(side="left", padx=10)

    # --- Refresh function ---
    def refresh_delivery_table():
        delivery_table.delete(*delivery_table.get_children())
        cursor.execute("SELECT * FROM delivery")
        for row in cursor.fetchall():
            delivery_table.insert("", "end", values=row)

    refresh_delivery_table()

    # --- Search Function ---
    def search_delivery(event=None):
        query = search_var.get().strip().lower()
        delivery_table.delete(*delivery_table.get_children())  # Clear current items
        
        cursor.execute("SELECT * FROM delivery")
        for row in cursor.fetchall():
            # Check if any relevant field contains the query
            if any(query in str(cell).lower() for cell in row):
                delivery_table.insert("", "end", values=row)

    # Bind key release to search function
    search_entry.bind("<KeyRelease>", search_delivery)






# ------INVENTORY HISTORY PAGE------
def show_inventory_history_page():
    clear_main_area()

    tk.Label(
        main_area,
        text="📜 Inventory History",
        font=("Arial", 26, "bold"),
        bg=config["colors"]["background"],
        fg=PRIMARY_COLOR
    ).pack(pady=15)



    # --- Style for bigger tabs with more spacing ---
    style = ttk.Style()
    style.configure(
        "Big.TNotebook.Tab",
        font=("Arial", 16, "bold"),
        padding=[20, 10]  # inside the tab: [horizontal, vertical]
    )
    style.layout("Big.TNotebook.Tab", [
        ("Notebook.tab", {"sticky": "nswe", "children":
            [("Notebook.padding", {"side": "top", "sticky": "nswe", "children":
                [("Notebook.label", {"sticky": ""})]
            })]
        })
    ])
    # Add space between tabs
    style.configure("Big.TNotebook", tabmargins=[5, 5, 10, 0])  # [left, top, right, bottom]



    # --- Notebook for tabs ---
    notebook = ttk.Notebook(main_area, style="Big.TNotebook")
    notebook.pack(fill="both", expand=True, padx=20, pady=10)

    tabs = {
        "Delivery": None,
        "POS": None,
        "Inventory Management": None
    }

    text_widgets = {}

    for tab_name in tabs.keys():
        frame = tk.Frame(notebook, bg="white")
        notebook.add(frame, text=tab_name)

        text_widget = tk.Text(frame, wrap="word", font=("Arial", 14), bg="white")
        scrollbar = tk.Scrollbar(frame, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        text_widgets[tab_name] = text_widget

    # Function to load history from JSON files
    def load_history(tab_name):
        text_widget = text_widgets[tab_name]
        text_widget.config(state="normal")
        text_widget.delete("1.0", tk.END)

        filename = ""
        if tab_name == "Delivery":
            filename = "delivery_history.json"
        elif tab_name == "POS":
            filename = "scan_history.json"
        elif tab_name == "Inventory Management":
            filename = "inventory_history.json"

        try:
            with open(filename, "r") as f:
                logs = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            logs = []

        if logs:
            for entry in logs:
                # POS history
                if tab_name == "POS" and isinstance(entry, dict):
                    sentence = (f"On {entry['datetime']}, '{entry['product_name']}' (Barcode: {entry['barcode']}) "
                                f"from category '{entry['category']}' was sold at price {entry['price']}. "
                                f"Remaining stock: {entry.get('remaining_stock', entry.get('quantity', 'N/A'))}.\n")
                    text_widget.insert("end", sentence)

                # Delivery history
                elif tab_name == "Delivery" and isinstance(entry, dict):
                    sentence = (f"On {entry.get('datetime', 'Unknown time')}, delivery occurred for "
                                f"'{entry.get('product_name', 'Unknown Product')}' (Barcode: {entry.get('barcode', 'N/A')}) "
                                f"with quantity {entry.get('quantity', 'N/A')}.\n")
                    text_widget.insert("end", sentence)

                # Inventory Management history
                elif tab_name == "Inventory Management" and isinstance(entry, dict):
                    action = entry.get("action", "Performed an action")
                    product = entry.get("product_name", "Unknown Product")
                    barcode = entry.get("barcode", "N/A")
                    qty = entry.get("quantity", "N/A")
                    datetime_str = entry.get("datetime", "Unknown time")
                    sentence = f"On {datetime_str}, {action} '{product}' (Barcode: {barcode}) with quantity {qty}.\n"
                    text_widget.insert("end", sentence)

                # Fallback for any other entries
                else:
                    text_widget.insert("end", str(entry) + "\n")
        else:
            text_widget.insert("end", "No activity yet.")

        text_widget.config(state="disabled")


    # Helper function to log inventory management actions
    def log_inventory_action(action_text, product_name, barcode, quantity):
        """Append a readable sentence to the inventory history JSON file."""
        filename = "inventory_history.json"
        try:
            with open(filename, "r") as f:
                logs = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            logs = []

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logs.append({
            "datetime": timestamp,
            "action": action_text,
            "product_name": product_name,
            "barcode": barcode,
            "quantity": quantity
        })

        with open(filename, "w") as f:
            json.dump(logs, f, indent=4)


    # Load all tabs initially
    for name in tabs.keys():
        load_history(name)

    # --- Clear History button ---
    def clear_history():
        current_tab = notebook.tab(notebook.select(), "text")
        confirm = messagebox.askyesno("Clear History", f"Are you sure you want to clear the {current_tab} history?")
        if confirm:
            filename = ""
            if current_tab == "Delivery":
                filename = "delivery_history.json"
            elif current_tab == "POS":
                filename = "scan_history.json"
            

            with open(filename, "w") as f:
                json.dump([], f)

            load_history(current_tab)
            messagebox.showinfo("Cleared", f"{current_tab} history cleared successfully.")

    clear_btn = tk.Button(main_area, text="Clear History", bg=config["colors"]["exit_button_bg"], fg="white",
                          font=("Arial", 14, "bold"), width=20, height=2, command=clear_history)
    clear_btn = tk.Button(
        main_area,
        text="Clear History",
        bg=config["colors"]["exit_button_bg"],
        fg="white",
        font=("Arial", 14, "bold"),
        width=15,  # Adjusted width
        height=2,
        command=clear_history
    )
    clear_btn.pack(side="left", padx=20, pady=10, anchor="w")




def log_delivery_action(action_text):
    """Append a readable sentence to the delivery history JSON file."""
    filename = "delivery_history.json"
    try:
        with open(filename, "r") as f:
            logs = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        logs = []

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logs.append(f"{timestamp} | {action_text}")

    with open(filename, "w") as f:
        json.dump(logs, f, indent=4)






# ---------- App Start ----------
def app_start():
    # Check session
    username = load_session()
    if username:
        show_main_menu()
    else:
        show_login_form()

app_start()
root.mainloop()

