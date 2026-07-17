import unittest

import app


class TaskTemplateTests(unittest.TestCase):
    def test_task_template_uses_title_and_defaults(self):
        lines = app.build_receipt_lines("task", {})

        self.assertIn("TASK", lines)
        self.assertIn("Untitled task", lines)

    def test_task_template_includes_priority_and_due_date(self):
        lines = app.build_receipt_lines(
            "task",
            {"title": "Ship it", "priority": "High", "due_date": "2026-07-20"},
        )

        self.assertIn("Priority: High", lines)
        self.assertIn("Due: 2026-07-20", lines)

    def test_task_template_includes_notes(self):
        lines = app.build_receipt_lines(
            "task", {"title": "Ship it", "notes": "Double check the build"}
        )

        self.assertIn("Notes:", lines)
        self.assertIn("Double check the build", lines)

    def test_unknown_template_type_falls_back_to_task(self):
        lines = app.build_receipt_lines("not-a-real-template", {"title": "Whoops"})

        self.assertIn("TASK", lines)
        self.assertIn("Whoops", lines)


class GroceryTemplateTests(unittest.TestCase):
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
        self.assertIn("Notes:", lines)
        self.assertIn("Buy the brand on sale", lines)

    def test_grocery_list_defaults_when_no_items(self):
        lines = app.build_receipt_lines("grocery", {"items": ""})

        self.assertIn("(add items)", lines)

    def test_grocery_list_skips_blank_lines_in_items(self):
        lines = app.build_receipt_lines("grocery", {"items": "milk\n\n\nbread"})

        self.assertIn("milk", lines)
        self.assertIn("bread", lines)
        self.assertNotIn("", lines[lines.index("milk") : lines.index("bread")])


class MessageTemplateTests(unittest.TestCase):
    def test_message_template_uses_plain_lines(self):
        # Note: the "From: <sender>" line is no longer part of
        # build_receipt_lines' output - it's added once, uniformly across
        # all template types, as a footer line by print_task().
        lines = app.build_receipt_lines(
            "message",
            {"message": "Hello there\nHow are you?"},
            sender_name="alice",
        )

        self.assertIn("MESSAGE", lines)
        self.assertIn("Hello there", lines)
        self.assertIn("How are you?", lines)
        self.assertNotIn("> Hello there", lines)
        self.assertNotIn("> How are you?", lines)

    def test_message_template_defaults_when_empty(self):
        lines = app.build_receipt_lines("message", {"message": ""})

        self.assertIn("No message entered.", lines)

    def test_message_template_drops_blank_lines(self):
        lines = app.build_receipt_lines("message", {"message": "Hi\n\nBye"})

        self.assertEqual(
            lines[2:], ["Hi", "Bye"], "blank lines within the message should be dropped"
        )


class RecipeTemplateTests(unittest.TestCase):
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
        self.assertIn("Servings: 2", lines)
        self.assertIn("Ingredients", lines)
        self.assertIn("pasta", lines)
        self.assertIn("olive oil", lines)
        self.assertIn("Steps", lines)
        self.assertIn("1. Boil pasta", lines)
        self.assertIn("2. Toss with oil", lines)

    def test_recipe_steps_are_only_listed_once_each(self):
        """Regression test: steps used to be appended twice - once plain,
        once numbered (e.g. ["Boil pasta", "1. Boil pasta"]). Each step
        should now appear exactly once, as a numbered line.
        """
        lines = app.build_receipt_lines(
            "recipe",
            {"title": "Pasta", "ingredients": "pasta", "steps": "Boil pasta\nToss with oil"},
        )

        self.assertNotIn("Boil pasta", lines)  # only the numbered form should exist
        self.assertNotIn("Toss with oil", lines)
        self.assertEqual(lines.count("1. Boil pasta"), 1)
        self.assertEqual(lines.count("2. Toss with oil"), 1)

    def test_recipe_defaults_when_missing_ingredients_and_steps(self):
        lines = app.build_receipt_lines("recipe", {"title": "Mystery dish"})

        self.assertIn("Add ingredients", lines)
        self.assertIn("Add steps", lines)

    def test_recipe_omits_servings_line_when_blank(self):
        lines = app.build_receipt_lines(
            "recipe", {"title": "Pasta", "ingredients": "pasta", "steps": "Boil"}
        )

        self.assertFalse(any(line.startswith("Servings:") for line in lines))


class ChoreTemplateTests(unittest.TestCase):
    def test_chore_list_checkboxes_each_item(self):
        lines = app.build_receipt_lines(
            "chore", {"title": "Weekend chores", "items": "Vacuum\nDishes"}
        )

        self.assertIn("CHORE LIST", lines)
        self.assertIn("[ ] Vacuum", lines)
        self.assertIn("[ ] Dishes", lines)

    def test_chore_list_defaults_when_no_items(self):
        lines = app.build_receipt_lines("chore", {"items": ""})

        self.assertIn("[ ] (add chore)", lines)


if __name__ == "__main__":
    unittest.main()
