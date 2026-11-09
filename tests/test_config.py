"""Tests for `src.config`. Run them from the project folder with:

    python -m unittest

They need no data, so they also run on a computer without the CSV files.
"""

import unittest

from src.config import PROJECT, RAW, RAW_FILES


class TestConfig(unittest.TestCase):
    """Checks on the paths and file names in `src.config`."""

    def test_nine_raw_files(self):
        """The Olist data set has nine tables, each with its own file."""
        self.assertEqual(len(RAW_FILES), 9)
        self.assertEqual(len(set(RAW_FILES.values())), 9)

    def test_raw_files_are_csv(self):
        """Every raw file is a CSV file."""
        for name in RAW_FILES.values():
            self.assertTrue(name.endswith(".csv"), name)

    def test_raw_folder_is_inside_project(self):
        """The raw data lives in data/raw inside the project folder."""
        self.assertEqual(RAW, PROJECT / "data" / "raw")


if __name__ == "__main__":
    unittest.main()
