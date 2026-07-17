import unittest

import app


class ReceiptTemplateTests(unittest.TestCase):
    def test_grocery_list_template_includes_items(self):
        lines = app.build_receipt_lines(
            "grocery",
            {
                "title": "Weekend shop",
                "items": "milk\nbread\neggs",
                "notes": "Buy the brand on sale",
            },
        )

        self.assertIn("GROCERY LIST", lines)
        self.assertIn("milk", lines)
        self.assertIn("bread", lines)
        self.assertIn("eggs", lines)

    def test_recipe_template_includes_ingredients_and_steps(self):
        lines = app.build_receipt_lines(
            "recipe",
            {
                "title": "Pasta",
                "ingredients": "pasta\nolive oil",
                "steps": "Boil pasta\nToss with oil",
                "servings": "2",
            },
        )

        self.assertIn("RECIPE CARD", lines)
        self.assertIn("Ingredients", lines)
        self.assertIn("pasta", lines)
        self.assertIn("Steps", lines)
        self.assertIn("Boil pasta", lines)

    def test_message_template_uses_sender_and_plain_lines(self):
        lines = app.build_receipt_lines(
            "message",
            {"message": "Hello there\nHow are you?"},
            sender_name="alice",
        )

        self.assertIn("MESSAGE", lines)
        self.assertIn("From: alice", lines)
        self.assertIn("Hello there", lines)
        self.assertIn("How are you?", lines)
        self.assertNotIn("> Hello there", lines)
        self.assertNotIn("> How are you?", lines)
