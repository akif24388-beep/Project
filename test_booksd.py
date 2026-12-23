import os
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch


class BooksdTests(unittest.TestCase):


    @classmethod
    def setUpClass(cls):

        cls.temp_directory = tempfile.TemporaryDirectory()

        cls.addClassCleanup(
            cls.temp_directory.cleanup
        )

        cls.database = str(
            Path(cls.temp_directory.name) / "test.db"
        )


        with patch.dict(os.environ, {

            "BOOKSD_DATABASE": cls.database,

            "BOOKSD_SECRET_KEY": "temporary-test-key"

        }):

            from app import create_app

            import seed_catalogue
            import seed_journal


            cls.app = create_app({

                "TESTING": True,

                "DATABASE": cls.database,

                "SECRET_KEY": "temporary-test-key"

            })



            with patch.object(
                seed_catalogue,
                "app",
                cls.app
            ):

                seed_catalogue.seed_catalogue()


            with patch.object(
                seed_journal,
                "app",
                cls.app
            ):

                seed_journal.seed_journal()


    def setUp(self):

        self.client = self.app.test_client()




    def test_database(self):

        from db import get_db


        with self.app.app_context():

            db = get_db()


            result = db.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]


            self.assertEqual(
                result,
                "ok"
            )


            foreign_keys = db.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()


            self.assertEqual(
                len(foreign_keys),
                0
            )




    def test_public_pages(self):

        pages = [

            "/",

            "/books",

            "/book/dune",

            "/members",

            "/lists",

            "/borrowing",

            "/journal",

            "/journal/a-season-for-stories",

            "/search",

            "/login",

            "/register"

        ]


        for page in pages:

            with self.subTest(page=page):

                response = self.client.get(page)

                self.assertEqual(
                    response.status_code,
                    200
                )




    def test_exact_book_search(self):

        response = self.client.get(
            "/find-book?q=Dune"
        )


        self.assertEqual(
            response.status_code,
            302
        )


        self.assertTrue(
            response.location.endswith("/book/dune")
        )




    def test_partial_search(self):

        response = self.client.get(
            "/search?q=Austen"
        )


        self.assertEqual(
            response.status_code,
            200
        )


        self.assertIn(
            b"Pride and Prejudice",
            response.data
        )



    def test_journal_search(self):

        response = self.client.get(
            "/search?q=Austen&type=article"
        )


        self.assertIn(
            b"The enduring Jane Austen",
            response.data
        )


    def test_admin_access(self):

        response = self.client.get("/admin")


        self.assertEqual(
            response.status_code,
            302
        )



    def test_error_page(self):

        response = self.client.get(
            "/this-page-does-not-exist"
        )


        self.assertEqual(
            response.status_code,
            404
        )


        self.assertIn(
            b"Booksd",
            response.data
        )


if __name__ == "__main__":

    unittest.main(verbosity=2)