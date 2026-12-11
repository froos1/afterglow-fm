import unittest

from update_utils import (
    extract_sha256,
    parse_version,
    validate_github_download_url,
)


class UpdateUtilsTests(unittest.TestCase):
    def test_parse_version_with_and_without_v(self):
        self.assertEqual(parse_version("v1.2.3"), (1, 2, 3))
        self.assertEqual(parse_version("1.2.3"), (1, 2, 3))

    def test_parse_version_rejects_non_stable_tags(self):
        with self.assertRaises(ValueError):
            parse_version("v1.2.3-beta")
        with self.assertRaises(ValueError):
            parse_version("latest")

    def test_extract_sha256(self):
        digest = "a" * 64
        self.assertEqual(extract_sha256(f"{digest}  setup.exe"), digest)
        self.assertIsNone(extract_sha256("not a checksum"))

    def test_download_url_requires_github_https(self):
        validate_github_download_url("https://github.com/froos1/afterglow-fm/releases")
        validate_github_download_url(
            "https://release-assets.githubusercontent.com/assets/abc"
        )
        with self.assertRaises(ValueError):
            validate_github_download_url("http://github.com/file.exe")
        with self.assertRaises(ValueError):
            validate_github_download_url("https://example.com/file.exe")


if __name__ == "__main__":
    unittest.main()
