"""
Tests for credit calculation logic.

Tests verify:
- Token estimation (1 token ~ 4 characters)
- Credit calculation formula: credits = (estimated_tokens / 100) * base_model_rate
- Rounding to 2 decimal places
- Minimum credit enforcement (1.00)
- Edge cases (empty text, None, various text lengths)
"""

import pytest
from main import (
    _calculate_credits_from_text,
    BASE_MODEL_RATE,
    MIN_CREDITS,
)


class TestCalculateCreditsFromText:
    """Test the _calculate_credits_from_text function."""

    def test_empty_string(self):
        """Empty string should result in 0 credits (before minimum is applied)."""
        result = _calculate_credits_from_text("")
        assert result == 0.0

    def test_single_character(self):
        """Single character = 0.25 tokens = 0.1 credits."""
        # 1 char / 4 = 0.25 tokens
        # 0.25 / 100 * 40 = 0.1 credits
        result = _calculate_credits_from_text("a")
        assert result == 0.1

    def test_four_characters(self):
        """Four characters = 1 token = 0.4 credits."""
        # 4 chars / 4 = 1 token
        # 1 / 100 * 40 = 0.4 credits
        result = _calculate_credits_from_text("abcd")
        assert result == 0.4

    def test_ten_characters(self):
        """Ten characters = 2.5 tokens = 1.0 credits."""
        # 10 chars / 4 = 2.5 tokens
        # 2.5 / 100 * 40 = 1.0 credits
        result = _calculate_credits_from_text("abcdefghij")
        assert result == 1.0

    def test_twenty_five_characters(self):
        """25 characters = 6.25 tokens = 2.5 credits."""
        # 25 chars / 4 = 6.25 tokens
        # 6.25 / 100 * 40 = 2.5 credits
        text = "a" * 25
        result = _calculate_credits_from_text(text)
        assert result == 2.5

    def test_one_hundred_characters(self):
        """100 characters = 25 tokens = 10.0 credits."""
        # 100 chars / 4 = 25 tokens
        # 25 / 100 * 40 = 10.0 credits
        text = "a" * 100
        result = _calculate_credits_from_text(text)
        assert result == 10.0

    def test_four_hundred_characters(self):
        """400 characters = 100 tokens = 40.0 credits."""
        # 400 chars / 4 = 100 tokens
        # 100 / 100 * 40 = 40.0 credits
        text = "a" * 400
        result = _calculate_credits_from_text(text)
        assert result == 40.0

    def test_rounding_to_two_decimal_places(self):
        """Results should be rounded to 2 decimal places."""
        # 3 chars / 4 = 0.75 tokens
        # 0.75 / 100 * 40 = 0.3 credits (exactly 0.3, no rounding needed)
        result = _calculate_credits_from_text("abc")
        assert result == 0.3

        # 7 chars / 4 = 1.75 tokens
        # 1.75 / 100 * 40 = 0.7 credits
        result = _calculate_credits_from_text("abcdefg")
        assert result == 0.7

        # 13 chars / 4 = 3.25 tokens
        # 3.25 / 100 * 40 = 1.3 credits
        result = _calculate_credits_from_text("abcdefghijklm")
        assert result == 1.3

        # 17 chars / 4 = 4.25 tokens
        # 4.25 / 100 * 40 = 1.7 credits
        result = _calculate_credits_from_text("abcdefghijklmnopq")
        assert result == 1.7

    def test_text_with_special_characters(self):
        """Special characters count as characters in the estimation."""
        # "Hello, world!" = 13 characters
        # 13 / 4 = 3.25 tokens
        # 3.25 / 100 * 40 = 1.3 credits
        result = _calculate_credits_from_text("Hello, world!")
        assert result == 1.3

    def test_text_with_apostrophes_and_dashes(self):
        """Apostrophes and dashes are counted as characters."""
        # "don't" = 5 characters
        # 5 / 4 = 1.25 tokens
        # 1.25 / 100 * 40 = 0.5 credits
        result = _calculate_credits_from_text("don't")
        assert result == 0.5

        # "well-known" = 10 characters
        # 10 / 4 = 2.5 tokens
        # 2.5 / 100 * 40 = 1.0 credits
        result = _calculate_credits_from_text("well-known")
        assert result == 1.0

    def test_very_long_text(self):
        """Test with a very long text string."""
        # 1000 chars / 4 = 250 tokens
        # 250 / 100 * 40 = 100.0 credits
        text = "a" * 1000
        result = _calculate_credits_from_text(text)
        assert result == 100.0

    def test_text_with_whitespace(self):
        """Whitespace characters count toward the total."""
        # "a b c" = 5 characters (including spaces)
        # 5 / 4 = 1.25 tokens
        # 1.25 / 100 * 40 = 0.5 credits
        result = _calculate_credits_from_text("a b c")
        assert result == 0.5

    def test_formula_verification(self):
        """Verify the formula matches expected calculation."""
        test_cases = [
            (0, 0.0),      # 0 chars = 0 tokens = 0 credits
            (1, 0.1),      # 1 char = 0.25 tokens = 0.1 credits
            (4, 0.4),      # 4 chars = 1 token = 0.4 credits
            (10, 1.0),     # 10 chars = 2.5 tokens = 1.0 credits
            (25, 2.5),     # 25 chars = 6.25 tokens = 2.5 credits
            (100, 10.0),   # 100 chars = 25 tokens = 10.0 credits
            (400, 40.0),   # 400 chars = 100 tokens = 40.0 credits
        ]

        for char_count, expected_credits in test_cases:
            text = "a" * char_count
            result = _calculate_credits_from_text(text)
            assert result == expected_credits, (
                f"Failed for {char_count} characters: "
                f"expected {expected_credits}, got {result}"
            )

    def test_all_results_are_rounded(self):
        """All results should be rounded to 2 decimal places."""
        # Test various lengths to ensure rounding works
        for length in range(1, 100):
            text = "a" * length
            result = _calculate_credits_from_text(text)
            # Check that result has at most 2 decimal places
            decimal_places = len(str(result).split(".")[1]) if "." in str(result) else 0
            assert decimal_places <= 2, (
                f"Result {result} has more than 2 decimal places for length {length}"
            )


class TestMinimumCreditEnforcement:
    """Test that minimum credit (1.00) is enforced in the main logic."""

    def test_minimum_credits_constant(self):
        """Verify MIN_CREDITS constant is 1.0."""
        assert MIN_CREDITS == 1.0

    def test_base_model_rate_constant(self):
        """Verify BASE_MODEL_RATE constant is 40."""
        assert BASE_MODEL_RATE == 40

    def test_minimum_applied_to_small_calculations(self):
        """When calculated credits < 1.0, minimum should be applied."""
        # Calculate credits for text that results in < 1.0 credits
        small_result = _calculate_credits_from_text("abc")  # 0.3 credits
        
        # In the main logic, this would be: max(MIN_CREDITS, round(small_result, 2))
        # So: max(1.0, 0.3) = 1.0
        final_credits = max(MIN_CREDITS, round(small_result, 2))
        assert final_credits == 1.0

    def test_minimum_not_applied_to_large_calculations(self):
        """When calculated credits >= 1.0, minimum should not change the result."""
        # Calculate credits for text that results in >= 1.0 credits
        large_result = _calculate_credits_from_text("abcdefghij")  # 1.0 credits
        
        # In the main logic: max(MIN_CREDITS, round(large_result, 2))
        # So: max(1.0, 1.0) = 1.0 (no change)
        final_credits = max(MIN_CREDITS, round(large_result, 2))
        assert final_credits == 1.0

        # Test with even larger result
        larger_result = _calculate_credits_from_text("a" * 100)  # 10.0 credits
        final_credits = max(MIN_CREDITS, round(larger_result, 2))
        assert final_credits == 10.0


class TestCreditCalculationEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_zero_length_string(self):
        """Zero-length string should return 0.0."""
        result = _calculate_credits_from_text("")
        assert result == 0.0

    def test_unicode_characters(self):
        """Unicode characters should be counted correctly."""
        # "Hello 世界" = 8 characters (including space)
        # 8 / 4 = 2 tokens
        # 2 / 100 * 40 = 0.8 credits
        result = _calculate_credits_from_text("Hello 世界")
        assert result == 0.8

    def test_newlines_and_tabs(self):
        """Newlines and tabs count as characters."""
        # "a\nb\tc" = 5 characters
        # 5 / 4 = 1.25 tokens
        # 1.25 / 100 * 40 = 0.5 credits
        result = _calculate_credits_from_text("a\nb\tc")
        assert result == 0.5

    def test_exact_minimum_threshold(self):
        """Test text length that results in exactly 1.0 credits."""
        # We need: (len(text) / 4) / 100 * 40 = 1.0
        # Solving: len(text) / 4 / 100 * 40 = 1.0
        # len(text) / 4 = 2.5
        # len(text) = 10
        result = _calculate_credits_from_text("a" * 10)
        assert result == 1.0

    def test_just_below_minimum_threshold(self):
        """Test text length that results in just below 1.0 credits."""
        # 9 chars / 4 = 2.25 tokens
        # 2.25 / 100 * 40 = 0.9 credits
        result = _calculate_credits_from_text("a" * 9)
        assert result == 0.9

    def test_just_above_minimum_threshold(self):
        """Test text length that results in just above 1.0 credits."""
        # 11 chars / 4 = 2.75 tokens
        # 2.75 / 100 * 40 = 1.1 credits
        result = _calculate_credits_from_text("a" * 11)
        assert result == 1.1


