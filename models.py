from datetime import date, timedelta


class BaseModel:
    fields = ("id",)

    def __init__(self, id):
        self._id = id

    @property
    def id(self):
        return self._id

    @classmethod
    def from_row(cls, row):
        return cls(**{name: row[name] for name in cls.fields})


class Book(BaseModel):
    fields = ("id", "title", "slug", "publication_year")

    def __init__(self, id, title, slug, publication_year=None):
        super().__init__(id)
        self.title = title
        self.slug = slug
        self.publication_year = publication_year

    def display_title(self):
        if self.publication_year is None:
            return self.title

        return f"{self.title} ({self.publication_year})"

    @classmethod
    def find_exact(cls, db, title):
        rows = db.execute("""
            SELECT id, title, slug, publication_year
            FROM books
            WHERE title = ? COLLATE NOCASE
            LIMIT 2
        """, (title,)).fetchall()

        if len(rows) == 1:
            return cls.from_row(rows[0])

        return None


class User(BaseModel):
    fields = ("id", "name", "username", "role")

    def __init__(self, id, name, username, role):
        super().__init__(id)
        self.name = name
        self.username = username
        self._role = role

    @property
    def role(self):
        return self._role

    def is_admin(self):
        return self.role == "admin"


class ReadingList(BaseModel):
    fields = ("id", "user_id", "title", "description", "is_public")

    def __init__(self, id, user_id, title, description, is_public):
        super().__init__(id)
        self.user_id = user_id
        self.title = title
        self.description = description
        self.is_public = bool(is_public)

    def belongs_to(self, user_id):
        return user_id is not None and self.user_id == user_id

    def can_view(self, user_id=None):
        return self.is_public or self.belongs_to(user_id)


class Loan(BaseModel):
    fields = ("id", "copy_id", "borrower_id", "duration_days",
              "status", "due_date")

    def __init__(self, id, copy_id, borrower_id, duration_days,
                 status, due_date=None):
        super().__init__(id)
        self.copy_id = copy_id
        self.borrower_id = borrower_id
        self.duration_days = duration_days
        self.status = status
        self.due_date = due_date

    def calculate_due_date(self, start_date=None):
        if start_date is None:
            start_date = date.today()

        return (start_date + timedelta(days=self.duration_days)).isoformat()

    def is_overdue(self, today=None):
        if self.status != "borrowed" or self.due_date is None:
            return False

        if today is None:
            today = date.today()

        return date.fromisoformat(self.due_date) < today