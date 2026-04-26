import tkinter as tk
from tkinter import ttk, messagebox
from pymongo import MongoClient
from bson import ObjectId


MONGO_URI = "mongodb://localhost:27017/"
DATABASE_NAME = "movie_watchlist_db"

client = MongoClient(MONGO_URI)
db = client[DATABASE_NAME]

users_collection = db["users"]
movies_collection = db["movies"]


COLOR_BG = "#F7F1FF"
COLOR_CARD = "#FFFFFF"
COLOR_PRIMARY = "#9B5DE5"
COLOR_PRIMARY_DARK = "#7B2CBF"
COLOR_SECONDARY = "#E9D8FD"
COLOR_ACCENT = "#C77DFF"
COLOR_TEXT = "#2D1B3D"
COLOR_MUTED = "#6B5B7B"
COLOR_BORDER = "#D8B4FE"

FONT_TITLE = ("Segoe UI", 20, "bold")
FONT_SUBTITLE = ("Segoe UI", 12, "bold")
FONT_NORMAL = ("Segoe UI", 10)
FONT_BUTTON = ("Segoe UI", 10, "bold")


def setup_style():
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "Treeview",
        background=COLOR_CARD,
        foreground=COLOR_TEXT,
        rowheight=30,
        fieldbackground=COLOR_CARD,
        bordercolor=COLOR_BORDER,
        borderwidth=1,
        font=FONT_NORMAL
    )

    style.configure(
        "Treeview.Heading",
        background=COLOR_PRIMARY,
        foreground="white",
        font=("Segoe UI", 10, "bold"),
        padding=8
    )

    style.map(
        "Treeview",
        background=[("selected", COLOR_ACCENT)],
        foreground=[("selected", "white")]
    )

    style.configure(
        "TCombobox",
        fieldbackground=COLOR_CARD,
        background=COLOR_SECONDARY,
        foreground=COLOR_TEXT,
        arrowcolor=COLOR_PRIMARY,
        padding=5
    )


def make_button(parent, text, command, variant="primary"):
    if variant == "primary":
        bg = COLOR_PRIMARY
        fg = "white"
        active = COLOR_PRIMARY_DARK
    elif variant == "secondary":
        bg = COLOR_SECONDARY
        fg = COLOR_TEXT
        active = COLOR_BORDER
    elif variant == "danger":
        bg = "#E0AAFF"
        fg = COLOR_TEXT
        active = "#C77DFF"
    else:
        bg = COLOR_PRIMARY
        fg = "white"
        active = COLOR_PRIMARY_DARK

    return tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=active,
        activeforeground="white",
        relief=tk.FLAT,
        bd=0,
        font=FONT_BUTTON,
        padx=14,
        pady=8,
        cursor="hand2"
    )


def make_label(parent, text, font=FONT_NORMAL):
    return tk.Label(
        parent,
        text=text,
        bg=parent["bg"],
        fg=COLOR_TEXT,
        font=font
    )


def make_entry(parent, width=25):
    return tk.Entry(
        parent,
        width=width,
        font=FONT_NORMAL,
        bg=COLOR_CARD,
        fg=COLOR_TEXT,
        relief=tk.FLAT,
        highlightthickness=1,
        highlightbackground=COLOR_BORDER,
        highlightcolor=COLOR_PRIMARY,
        insertbackground=COLOR_PRIMARY
    )


def make_card(parent, title):
    return tk.LabelFrame(
        parent,
        text=title,
        bg=COLOR_CARD,
        fg=COLOR_PRIMARY_DARK,
        font=FONT_SUBTITLE,
        bd=1,
        relief=tk.SOLID,
        padx=10,
        pady=10,
        labelanchor="n"
    )


def get_users():
    return list(users_collection.find())


def get_movies(filter_query=None):
    if filter_query is None:
        filter_query = {}
    return list(movies_collection.find(filter_query))


def get_selected_user():
    username = user_combo.get()
    if not username:
        return None
    return users_collection.find_one({"username": username})


def get_selected_movie():
    selected = movies_tree.selection()
    if not selected:
        return None

    movie_id = movies_tree.item(selected[0])["values"][0]
    return movies_collection.find_one({"_id": ObjectId(movie_id)})


def refresh_users():
    users = get_users()
    user_combo["values"] = [user["username"] for user in users]


def refresh_movies():
    for row in movies_tree.get_children():
        movies_tree.delete(row)

    title_filter = title_entry.get().strip()
    genre_filter = genre_entry.get().strip()
    year_filter = year_entry.get().strip()

    query = {}

    if title_filter:
        query["title"] = {"$regex": title_filter, "$options": "i"}

    if genre_filter:
        query["genres"] = {"$regex": genre_filter, "$options": "i"}

    if year_filter:
        try:
            query["year"] = int(year_filter)
        except ValueError:
            messagebox.showerror("Error", "Year must be a number.")
            return

    movies = get_movies(query)

    for movie in movies:
        movies_tree.insert(
            "",
            tk.END,
            values=(
                str(movie["_id"]),
                movie.get("title", ""),
                movie.get("year", ""),
                ", ".join(movie.get("genres", [])),
                movie.get("rating", "")
            )
        )


def refresh_watchlist():
    for row in watchlist_tree.get_children():
        watchlist_tree.delete(row)

    for row in watched_tree.get_children():
        watched_tree.delete(row)

    user = get_selected_user()

    if not user:
        return

    watchlist = user.get("watchlist", [])

    for item in watchlist:
        movie_id = item.get("movie_id")
        status = item.get("status", "want_to_watch")

        movie = movies_collection.find_one({"_id": ObjectId(movie_id)})

        if movie:
            values = (
                str(movie["_id"]),
                movie.get("title", ""),
                movie.get("year", ""),
                ", ".join(movie.get("genres", [])),
                status
            )

            if status == "watched":
                watched_tree.insert("", tk.END, values=values)
            else:
                watchlist_tree.insert("", tk.END, values=values)


def add_to_watchlist():
    user = get_selected_user()
    movie = get_selected_movie()

    if not user:
        messagebox.showwarning("Warning", "Please select a user.")
        return

    if not movie:
        messagebox.showwarning("Warning", "Please select a movie.")
        return

    movie_id = str(movie["_id"])

    for item in user.get("watchlist", []):
        if item.get("movie_id") == movie_id:
            messagebox.showinfo("Information", "This movie is already in the watchlist.")
            return

    users_collection.update_one(
        {"_id": user["_id"]},
        {
            "$push": {
                "watchlist": {
                    "movie_id": movie_id,
                    "status": "want_to_watch"
                }
            }
        }
    )

    messagebox.showinfo("Success", "Movie added to Want to Watch.")
    refresh_watchlist()


def mark_as_watched():
    user = get_selected_user()

    if not user:
        messagebox.showwarning("Warning", "Please select a user.")
        return

    selected = watchlist_tree.selection()

    if not selected:
        messagebox.showwarning("Warning", "Please select a movie from Want to Watch.")
        return

    movie_id = watchlist_tree.item(selected[0])["values"][0]

    users_collection.update_one(
        {
            "_id": user["_id"],
            "watchlist.movie_id": movie_id
        },
        {
            "$set": {
                "watchlist.$.status": "watched"
            }
        }
    )

    messagebox.showinfo("Success", "Movie marked as watched.")
    refresh_watchlist()


def remove_from_watchlist():
    user = get_selected_user()

    if not user:
        messagebox.showwarning("Warning", "Please select a user.")
        return

    selected = watchlist_tree.selection()

    if not selected:
        messagebox.showwarning("Warning", "Please select a movie from Want to Watch.")
        return

    movie_id = watchlist_tree.item(selected[0])["values"][0]

    users_collection.update_one(
        {"_id": user["_id"]},
        {
            "$pull": {
                "watchlist": {
                    "movie_id": movie_id
                }
            }
        }
    )

    messagebox.showinfo("Success", "Movie removed from watchlist.")
    refresh_watchlist()


def remove_from_watched():
    user = get_selected_user()

    if not user:
        messagebox.showwarning("Warning", "Please select a user.")
        return

    selected = watched_tree.selection()

    if not selected:
        messagebox.showwarning("Warning", "Please select a movie from Watched Movies.")
        return

    movie_id = watched_tree.item(selected[0])["values"][0]

    users_collection.update_one(
        {"_id": user["_id"]},
        {
            "$pull": {
                "watchlist": {
                    "movie_id": movie_id
                }
            }
        }
    )

    messagebox.showinfo("Success", "Movie removed from watched list.")
    refresh_watchlist()


def clear_filters():
    title_entry.delete(0, tk.END)
    genre_entry.delete(0, tk.END)
    year_entry.delete(0, tk.END)
    refresh_movies()


def show_statistics():
    stats_window = tk.Toplevel(root)
    stats_window.title("Aggregation Statistics")
    stats_window.geometry("700x500")
    stats_window.configure(bg=COLOR_BG)

    title = tk.Label(
        stats_window,
        text="Aggregation Statistics",
        bg=COLOR_BG,
        fg=COLOR_PRIMARY_DARK,
        font=FONT_TITLE
    )
    title.pack(pady=15)

    container = tk.Frame(stats_window, bg=COLOR_CARD, bd=0)
    container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    text = tk.Text(
        container,
        wrap=tk.WORD,
        bg=COLOR_CARD,
        fg=COLOR_TEXT,
        font=("Segoe UI", 10),
        relief=tk.FLAT,
        padx=15,
        pady=15
    )
    text.pack(fill=tk.BOTH, expand=True)

    text.insert(tk.END, "1. Number of movies by genre:\n")
    text.insert(tk.END, "-" * 50 + "\n")

    pipeline_genres = [
        {"$unwind": "$genres"},
        {
            "$group": {
                "_id": "$genres",
                "count": {"$sum": 1}
            }
        },
        {"$sort": {"count": -1}}
    ]

    for item in movies_collection.aggregate(pipeline_genres):
        text.insert(tk.END, f"Genre: {item['_id']} | Count: {item['count']}\n")

    text.insert(tk.END, "\n2. Average rating by genre:\n")
    text.insert(tk.END, "-" * 50 + "\n")

    pipeline_rating = [
        {"$unwind": "$genres"},
        {
            "$group": {
                "_id": "$genres",
                "average_rating": {"$avg": "$rating"}
            }
        },
        {"$sort": {"average_rating": -1}}
    ]

    for item in movies_collection.aggregate(pipeline_rating):
        text.insert(
            tk.END,
            f"Genre: {item['_id']} | Average rating: {round(item['average_rating'], 2)}\n"
        )

    text.insert(tk.END, "\n3. Number of movies in each user's watchlist:\n")
    text.insert(tk.END, "-" * 50 + "\n")

    pipeline_users = [
        {
            "$project": {
                "username": 1,
                "watchlist_count": {"$size": "$watchlist"}
            }
        },
        {"$sort": {"watchlist_count": -1}}
    ]

    for item in users_collection.aggregate(pipeline_users):
        text.insert(
            tk.END,
            f"User: {item['username']} | Movies: {item['watchlist_count']}\n"
        )

    text.config(state=tk.DISABLED)


def add_movie_window():
    window = tk.Toplevel(root)
    window.title("Add Movie")
    window.geometry("430x430")
    window.configure(bg=COLOR_BG)

    tk.Label(
        window,
        text="Add New Movie",
        bg=COLOR_BG,
        fg=COLOR_PRIMARY_DARK,
        font=FONT_TITLE
    ).pack(pady=18)

    form = tk.Frame(window, bg=COLOR_CARD)
    form.pack(fill=tk.BOTH, expand=True, padx=25, pady=10)

    make_label(form, "Title:", FONT_SUBTITLE).pack(anchor="w", padx=20, pady=(20, 5))
    title_input = make_entry(form, 40)
    title_input.pack(padx=20, fill=tk.X)

    make_label(form, "Year:", FONT_SUBTITLE).pack(anchor="w", padx=20, pady=(12, 5))
    year_input = make_entry(form, 40)
    year_input.pack(padx=20, fill=tk.X)

    make_label(form, "Genres separated by comma:", FONT_SUBTITLE).pack(anchor="w", padx=20, pady=(12, 5))
    genres_input = make_entry(form, 40)
    genres_input.pack(padx=20, fill=tk.X)

    make_label(form, "Rating:", FONT_SUBTITLE).pack(anchor="w", padx=20, pady=(12, 5))
    rating_input = make_entry(form, 40)
    rating_input.pack(padx=20, fill=tk.X)

    def save_movie():
        title = title_input.get().strip()
        year = year_input.get().strip()
        genres = genres_input.get().strip()
        rating = rating_input.get().strip()

        if not title or not year or not genres or not rating:
            messagebox.showerror("Error", "Please fill in all fields.")
            return

        try:
            year = int(year)
            rating = float(rating)
        except ValueError:
            messagebox.showerror("Error", "Year and rating must be numbers.")
            return

        genres_array = [genre.strip() for genre in genres.split(",")]

        movies_collection.insert_one(
            {
                "title": title,
                "year": year,
                "genres": genres_array,
                "rating": rating
            }
        )

        messagebox.showinfo("Success", "Movie added successfully.")
        refresh_movies()
        window.destroy()

    make_button(form, "Save Movie", save_movie).pack(pady=25)


def add_user_window():
    window = tk.Toplevel(root)
    window.title("Add User")
    window.geometry("400x330")
    window.configure(bg=COLOR_BG)

    tk.Label(
        window,
        text="Add User",
        bg=COLOR_BG,
        fg=COLOR_PRIMARY_DARK,
        font=FONT_TITLE
    ).pack(pady=18)

    form = tk.Frame(window, bg=COLOR_CARD)
    form.pack(fill=tk.BOTH, expand=True, padx=25, pady=10)

    make_label(form, "Username:", FONT_SUBTITLE).pack(anchor="w", padx=20, pady=(25, 5))
    username_input = make_entry(form, 35)
    username_input.pack(padx=20, fill=tk.X)

    make_label(form, "Email:", FONT_SUBTITLE).pack(anchor="w", padx=20, pady=(15, 5))
    email_input = make_entry(form, 35)
    email_input.pack(padx=20, fill=tk.X)

    def save_user():
        username = username_input.get().strip()
        email = email_input.get().strip()

        if not username or not email:
            messagebox.showerror("Error", "Please fill in all fields.")
            return

        existing_user = users_collection.find_one({"username": username})

        if existing_user:
            messagebox.showerror("Error", "This user already exists.")
            return

        users_collection.insert_one(
            {
                "username": username,
                "email": email,
                "watchlist": []
            }
        )

        messagebox.showinfo("Success", "User added successfully.")
        refresh_users()
        window.destroy()

    make_button(form, "Save User", save_user).pack(pady=30)


root = tk.Tk()
root.title("Movie Watchlist App - MongoDB Project")
root.geometry("1400x760")
root.configure(bg=COLOR_BG)

setup_style()

header = tk.Frame(root, bg=COLOR_PRIMARY_DARK, height=80)
header.pack(fill=tk.X)

tk.Label(
    header,
    text="Movie Watchlist App",
    bg=COLOR_PRIMARY_DARK,
    fg="white",
    font=("Segoe UI", 24, "bold")
).pack(side=tk.LEFT, padx=25, pady=18)

tk.Label(
    header,
    text="Python + MongoDB",
    bg=COLOR_PRIMARY_DARK,
    fg="#E9D8FD",
    font=("Segoe UI", 11)
).pack(side=tk.LEFT, padx=5, pady=25)

top_frame = tk.Frame(root, bg=COLOR_BG)
top_frame.pack(fill=tk.X, padx=20, pady=15)

make_label(top_frame, "Select user:", FONT_SUBTITLE).pack(side=tk.LEFT, padx=(0, 8))

user_combo = ttk.Combobox(top_frame, width=28, state="readonly", font=FONT_NORMAL)
user_combo.pack(side=tk.LEFT, padx=8, ipady=4)
user_combo.bind("<<ComboboxSelected>>", lambda event: refresh_watchlist())

make_button(top_frame, "Add User", add_user_window, "secondary").pack(side=tk.LEFT, padx=6)
make_button(top_frame, "Aggregation Statistics", show_statistics, "primary").pack(side=tk.LEFT, padx=6)

filters_frame = tk.Frame(root, bg=COLOR_CARD, bd=0)
filters_frame.pack(fill=tk.X, padx=20, pady=5)

tk.Label(
    filters_frame,
    text="Movie Filters",
    bg=COLOR_CARD,
    fg=COLOR_PRIMARY_DARK,
    font=FONT_SUBTITLE
).pack(anchor="w", padx=15, pady=(12, 5))

filters_inner = tk.Frame(filters_frame, bg=COLOR_CARD)
filters_inner.pack(fill=tk.X, padx=15, pady=(5, 15))

make_label(filters_inner, "Title:").pack(side=tk.LEFT, padx=(0, 5))
title_entry = make_entry(filters_inner, 20)
title_entry.pack(side=tk.LEFT, padx=5, ipady=5)

make_label(filters_inner, "Genre:").pack(side=tk.LEFT, padx=(15, 5))
genre_entry = make_entry(filters_inner, 20)
genre_entry.pack(side=tk.LEFT, padx=5, ipady=5)

make_label(filters_inner, "Year:").pack(side=tk.LEFT, padx=(15, 5))
year_entry = make_entry(filters_inner, 10)
year_entry.pack(side=tk.LEFT, padx=5, ipady=5)

make_button(filters_inner, "Search", refresh_movies).pack(side=tk.LEFT, padx=8)
make_button(filters_inner, "Clear", clear_filters, "secondary").pack(side=tk.LEFT, padx=5)
make_button(filters_inner, "Add Movie", add_movie_window, "primary").pack(side=tk.RIGHT, padx=5)

main_frame = tk.Frame(root, bg=COLOR_BG)
main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

main_frame.grid_columnconfigure(0, weight=1, uniform="tables")
main_frame.grid_columnconfigure(1, weight=1, uniform="tables")
main_frame.grid_columnconfigure(2, weight=1, uniform="tables")
main_frame.grid_rowconfigure(0, weight=1)

movies_frame = make_card(main_frame, "All Movies")
movies_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

movies_frame.grid_columnconfigure(0, weight=1)
movies_frame.grid_rowconfigure(1, weight=1)

movies_actions = tk.Frame(movies_frame, bg=COLOR_CARD)
movies_actions.grid(row=0, column=0, sticky="ew", padx=5, pady=(5, 8))

make_button(
    movies_actions,
    "Add to Want to Watch",
    add_to_watchlist,
    "primary"
).pack(side=tk.LEFT, padx=5)

movies_columns = ("ID", "Title", "Year", "Genres", "Rating")

movies_tree = ttk.Treeview(
    movies_frame,
    columns=movies_columns,
    show="headings",
    height=18
)

for col in movies_columns:
    movies_tree.heading(col, text=col)

movies_tree.column("ID", width=100)
movies_tree.column("Title", width=130)
movies_tree.column("Year", width=55)
movies_tree.column("Genres", width=150)
movies_tree.column("Rating", width=60)

movies_tree.grid(row=1, column=0, sticky="nsew", padx=5, pady=8)

watchlist_frame = make_card(main_frame, "Want to Watch")
watchlist_frame.grid(row=0, column=1, sticky="nsew", padx=8)

watchlist_frame.grid_columnconfigure(0, weight=1)
watchlist_frame.grid_rowconfigure(1, weight=1)

watchlist_actions = tk.Frame(watchlist_frame, bg=COLOR_CARD)
watchlist_actions.grid(row=0, column=0, sticky="ew", padx=5, pady=(5, 8))

make_button(
    watchlist_actions,
    "Mark as Watched",
    mark_as_watched,
    "primary"
).pack(side=tk.LEFT, padx=5)

make_button(
    watchlist_actions,
    "Remove",
    remove_from_watchlist,
    "danger"
).pack(side=tk.LEFT, padx=5)

watchlist_columns = ("ID", "Title", "Year", "Genres", "Status")

watchlist_tree = ttk.Treeview(
    watchlist_frame,
    columns=watchlist_columns,
    show="headings",
    height=18
)

for col in watchlist_columns:
    watchlist_tree.heading(col, text=col)

watchlist_tree.column("ID", width=100)
watchlist_tree.column("Title", width=130)
watchlist_tree.column("Year", width=55)
watchlist_tree.column("Genres", width=140)
watchlist_tree.column("Status", width=90)

watchlist_tree.grid(row=1, column=0, sticky="nsew", padx=5, pady=8)

watched_frame = make_card(main_frame, "Watched Movies")
watched_frame.grid(row=0, column=2, sticky="nsew", padx=(8, 0))

watched_frame.grid_columnconfigure(0, weight=1)
watched_frame.grid_rowconfigure(1, weight=1)

watched_actions = tk.Frame(watched_frame, bg=COLOR_CARD)
watched_actions.grid(row=0, column=0, sticky="ew", padx=5, pady=(5, 8))

make_button(
    watched_actions,
    "Remove from Watched",
    remove_from_watched,
    "danger"
).pack(side=tk.LEFT, padx=5)

watched_columns = ("ID", "Title", "Year", "Genres", "Status")

watched_tree = ttk.Treeview(
    watched_frame,
    columns=watched_columns,
    show="headings",
    height=18
)

for col in watched_columns:
    watched_tree.heading(col, text=col)

watched_tree.column("ID", width=100)
watched_tree.column("Title", width=130)
watched_tree.column("Year", width=55)
watched_tree.column("Genres", width=140)
watched_tree.column("Status", width=90)

watched_tree.grid(row=1, column=0, sticky="nsew", padx=5, pady=8)

footer = tk.Frame(root, bg=COLOR_BG)
footer.pack(fill=tk.X, padx=20, pady=(0, 10))

tk.Label(
    footer,
    text="Global Databases Project | Arrays • Aggregation • Filters • MongoDB",
    bg=COLOR_BG,
    fg=COLOR_MUTED,
    font=("Segoe UI", 9)
).pack(side=tk.RIGHT)

refresh_users()
refresh_movies()

root.mainloop()