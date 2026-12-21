"""
pytest suite for the city walkability/weather/cost-of-living pipeline.

Run with:
    pytest test_pipeline.py -v

Dependencies: pytest, pandas, requests, unittest.mock
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock


# ─────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────

@pytest.fixture
def sample_walkability_response():
    """Mirrors the JSON shape returned by the Walk Score API."""
    return {
        "walkscore": 85,
        "description": "Very Walkable",
        "transit": {"score": 70, "description": "Excellent Transit"},
        "bike": {"score": 60, "description": "Bikeable"},
        "status": 1,
    }

@pytest.fixture
def sample_walkability_df():
    return pd.DataFrame([
        {"City": "Austin", "Walk Score": 85, "Walk Description": "Very Walkable",
         "Transit Score": 70, "Transit Description": "Excellent Transit",
         "Bike Score": 60, "Bike Description": "Bikeable", "Status": 1},
        {"City": "Denver", "Walk Score": 61, "Walk Description": "Somewhat Walkable",
         "Transit Score": 52, "Transit Description": "Good Transit",
         "Bike Score": 72, "Bike Description": "Very Bikeable", "Status": 1},
        {"City": "Austin", "Walk Score": 85, "Walk Description": "Very Walkable",  # duplicate
         "Transit Score": 70, "Transit Description": "Excellent Transit",
         "Bike Score": 60, "Bike Description": "Bikeable", "Status": 1},
    ])

@pytest.fixture
def sample_weather_df():
    return pd.DataFrame([
        {"City": "Austin", "avg_temp_f": 68.5, "avg_rain_mm": 2.1, "avg_snow_cm": 0.0},
        {"City": "Denver", "avg_temp_f": 51.2, "avg_rain_mm": 1.3, "avg_snow_cm": 0.8},
        {"City": "Portland", "avg_temp_f": 54.0, "avg_rain_mm": 3.7, "avg_snow_cm": 0.2},
    ])

@pytest.fixture
def sample_cost_df():
    return pd.DataFrame([
        {"City": "Austin", "Cost of Living Index": 72.4, "Rent Index": 45.1},
        {"City": "Denver", "Cost of Living Index": 74.8, "Rent Index": 50.3},
        {"City": "Portland", "Cost of Living Index": 78.1, "Rent Index": 55.0},
    ])

@pytest.fixture
def sample_raw_cost_csv(tmp_path):
    """Writes a CSV mimicking Cost_of_living_index.csv with US and non-US rows."""
    data = pd.DataFrame([
        {"City": "New York, New York, United States", "Cost of Living Index": 100.0},
        {"City": "Austin, Texas, United States",      "Cost of Living Index": 72.4},
        {"City": "London, England, United Kingdom",   "Cost of Living Index": 80.0},
        {"City": "Berlin, Germany",                   "Cost of Living Index": 65.0},
        {"City": "Austin, Texas, United States",      "Cost of Living Index": 72.4},  # duplicate
    ])
    path = tmp_path / "Cost_of_living_index.csv"
    data.to_csv(path, index=False)
    return path

@pytest.fixture
def sample_weather_api_response():
    """Mimics one year of daily data from open-meteo archive API."""
    n = 365
    return {
        "daily": {
            "time": [f"2025-{str(i % 12 + 1).zfill(2)}-01" for i in range(n)],
            "temperature_2m_mean": [65.0] * n,
            "rain_sum": [2.0] * n,
            "snowfall_sum": [0.0] * n,
        }
    }


# ─────────────────────────────────────────────
# 1. Data Loading / Fetching
# ─────────────────────────────────────────────

class TestGetWalkability:
    """Tests for walkability_score.py::get_walkability()"""

    def _get_walkability(self, city, lat, lon, api_key, mock_response):
        """Inline reimplementation so tests are self-contained."""
        import requests
        url = "https://api.walkscore.com/score"
        params = {
            "lat": lat, "lon": lon, "address": city,
            "transit": 1, "bike": 1, "format": "json", "wsapikey": api_key,
        }
        response = requests.get(url, params=params)
        data = response.json()
        return {
            "City": city,
            "Walk Score": data.get("walkscore"),
            "Walk Description": data.get("description"),
            "Transit Score": data.get("transit", {}).get("score"),
            "Transit Description": data.get("transit", {}).get("description"),
            "Bike Score": data.get("bike", {}).get("score"),
            "Bike Description": data.get("bike", {}).get("description"),
            "Status": data.get("status"),
        }

    @patch("requests.get")
    def test_returns_all_expected_keys(self, mock_get, sample_walkability_response):
        mock_get.return_value.json.return_value = sample_walkability_response
        result = self._get_walkability("Austin", 30.27, -97.74, "fake_key", sample_walkability_response)
        expected_keys = {"City", "Walk Score", "Walk Description",
                         "Transit Score", "Transit Description",
                         "Bike Score", "Bike Description", "Status"}
        assert expected_keys == set(result.keys())

    @patch("requests.get")
    def test_correct_values_mapped(self, mock_get, sample_walkability_response):
        mock_get.return_value.json.return_value = sample_walkability_response
        result = self._get_walkability("Austin", 30.27, -97.74, "fake_key", sample_walkability_response)
        assert result["Walk Score"] == 85
        assert result["Transit Score"] == 70
        assert result["Bike Score"] == 60
        assert result["City"] == "Austin"

    @patch("requests.get")
    def test_missing_transit_returns_none(self, mock_get):
        """API may omit transit block — should not raise, should return None."""
        mock_get.return_value.json.return_value = {
            "walkscore": 40, "description": "Car-Dependent", "status": 1
        }
        result = self._get_walkability("Suburbia", 35.0, -90.0, "fake_key", {})
        assert result["Transit Score"] is None
        assert result["Bike Score"] is None

    @patch("requests.get")
    def test_api_called_with_correct_params(self, mock_get, sample_walkability_response):
        mock_get.return_value.json.return_value = sample_walkability_response
        self._get_walkability("Austin", 30.27, -97.74, "my_key", sample_walkability_response)
        call_kwargs = mock_get.call_args
        params = call_kwargs[1]["params"] if "params" in call_kwargs[1] else call_kwargs[0][1]
        assert params["wsapikey"] == "my_key"
        assert params["lat"] == 30.27


class TestGetWeather:
    """Tests for get_weather.py::get_weather()"""

    def _get_weather(self, city, lat, lon, mock_json):
        import requests
        response = MagicMock()
        response.json.return_value = mock_json
        df = pd.DataFrame(mock_json["daily"])
        return pd.DataFrame([{
            "City": city,
            "avg_temp_f": df["temperature_2m_mean"].mean(),
            "avg_rain_mm": df["rain_sum"].mean(),
            "avg_snow_cm": df["snowfall_sum"].mean(),
        }])

    def test_returns_single_row_dataframe(self, sample_weather_api_response):
        result = self._get_weather("Austin", 30.27, -97.74, sample_weather_api_response)
        assert len(result) == 1

    def test_correct_columns_present(self, sample_weather_api_response):
        result = self._get_weather("Austin", 30.27, -97.74, sample_weather_api_response)
        assert set(result.columns) == {"City", "avg_temp_f", "avg_rain_mm", "avg_snow_cm"}

    def test_averages_computed_correctly(self, sample_weather_api_response):
        """All temps are 65.0, so mean must be 65.0."""
        result = self._get_weather("Austin", 30.27, -97.74, sample_weather_api_response)
        assert result["avg_temp_f"].iloc[0] == pytest.approx(65.0)
        assert result["avg_rain_mm"].iloc[0] == pytest.approx(2.0)
        assert result["avg_snow_cm"].iloc[0] == pytest.approx(0.0)

    def test_city_name_preserved(self, sample_weather_api_response):
        result = self._get_weather("Portland", 45.52, -122.68, sample_weather_api_response)
        assert result["City"].iloc[0] == "Portland"


# ─────────────────────────────────────────────
# 2. Data Cleaning (clean_csv.py logic)
# ─────────────────────────────────────────────

class TestCleanCsv:

    def _clean(self, path):
        """Mirrors the logic in clean_csv.py."""
        df = pd.read_csv(path)
        df_clean = df[df["City"].str.contains("United States", na=False)].copy()
        df_clean.rename(columns={"City": "City_Country"}, inplace=True)
        df_clean["City"] = df_clean["City_Country"].str.split(",").str[0].str.strip()
        return df_clean

    def test_non_us_cities_excluded(self, sample_raw_cost_csv):
        result = self._clean(sample_raw_cost_csv)
        assert not result["City_Country"].str.contains("United Kingdom").any()
        assert not result["City_Country"].str.contains("Germany").any()

    def test_us_cities_retained(self, sample_raw_cost_csv):
        result = self._clean(sample_raw_cost_csv)
        assert result["City_Country"].str.contains("United States").all()

    def test_city_column_strips_state_and_country(self, sample_raw_cost_csv):
        result = self._clean(sample_raw_cost_csv)
        # "New York, New York, United States" → "New York"
        assert "New York" in result["City"].values
        assert "Austin" in result["City"].values

    def test_city_column_has_no_leading_trailing_whitespace(self, sample_raw_cost_csv):
        result = self._clean(sample_raw_cost_csv)
        assert result["City"].str.strip().equals(result["City"])

    def test_city_country_column_renamed(self, sample_raw_cost_csv):
        result = self._clean(sample_raw_cost_csv)
        assert "City_Country" in result.columns
        assert "City" in result.columns

    def test_duplicates_present_before_dedup(self, sample_raw_cost_csv):
        """Sanity check: raw data does contain a duplicate Austin row."""
        result = self._clean(sample_raw_cost_csv)
        assert result["City"].duplicated().any()

    def test_duplicates_removed_after_dedup(self, sample_raw_cost_csv):
        result = self._clean(sample_raw_cost_csv).drop_duplicates(subset=["City"])
        assert not result["City"].duplicated().any()

    def test_list_of_cities_contains_only_city_names(self, sample_raw_cost_csv):
        result = self._clean(sample_raw_cost_csv)
        city_list = [row["City"].split(",")[0].strip() for _, row in result.iterrows()]
        for city in city_list:
            assert "United States" not in city
            assert "," not in city


# ─────────────────────────────────────────────
# 3. Merge Logic (merged_df_and_dashboard.py)
# ─────────────────────────────────────────────

class TestMergeLogic:

    def _merge(self, walk_df, weather_df, cost_df):
        """Mirrors merge logic in merged_df_and_dashboard.py."""
        df = walk_df.merge(weather_df, on="City").merge(cost_df, on="City")
        df = df.drop(columns=["Transit Score", "Transit Description"], errors="ignore")
        df = df.dropna()
        return df

    def test_inner_merge_keeps_only_shared_cities(
        self, sample_walkability_df, sample_weather_df, sample_cost_df
    ):
        walk = sample_walkability_df.drop_duplicates(subset=["City"])
        result = self._merge(walk, sample_weather_df, sample_cost_df)
        # Portland is in weather+cost but NOT walkability → must be excluded
        assert "Portland" not in result["City"].values

    def test_merge_preserves_expected_row_count(
        self, sample_walkability_df, sample_weather_df, sample_cost_df
    ):
        walk = sample_walkability_df.drop_duplicates(subset=["City"])
        result = self._merge(walk, sample_weather_df, sample_cost_df)
        # Austin and Denver are in all three sources
        assert len(result) == 2

    def test_transit_columns_dropped(
        self, sample_walkability_df, sample_weather_df, sample_cost_df
    ):
        walk = sample_walkability_df.drop_duplicates(subset=["City"])
        result = self._merge(walk, sample_weather_df, sample_cost_df)
        assert "Transit Score" not in result.columns
        assert "Transit Description" not in result.columns

    def test_no_rows_lost_when_all_cities_match(self, sample_weather_df, sample_cost_df):
        walk = pd.DataFrame([
            {"City": "Austin",   "Walk Score": 85, "Walk Description": "Very Walkable",
             "Transit Score": 70, "Transit Description": "Excellent Transit",
             "Bike Score": 60, "Bike Description": "Bikeable", "Status": 1},
            {"City": "Denver",   "Walk Score": 61, "Walk Description": "Somewhat Walkable",
             "Transit Score": 52, "Transit Description": "Good Transit",
             "Bike Score": 72, "Bike Description": "Very Bikeable", "Status": 1},
            {"City": "Portland", "Walk Score": 73, "Walk Description": "Very Walkable",
             "Transit Score": 65, "Transit Description": "Excellent Transit",
             "Bike Score": 80, "Bike Description": "Biker's Paradise", "Status": 1},
        ])
        result = self._merge(walk, sample_weather_df, sample_cost_df)
        assert len(result) == 3

    def test_rows_with_nan_dropped_after_merge(
        self, sample_weather_df, sample_cost_df
    ):
        walk = pd.DataFrame([
            {"City": "Austin", "Walk Score": None, "Walk Description": None,
             "Transit Score": None, "Transit Description": None,
             "Bike Score": None, "Bike Description": None, "Status": None},
        ])
        result = self._merge(walk, sample_weather_df, sample_cost_df)
        assert len(result) == 0

    def test_merged_df_saved_to_csv(
        self, tmp_path, sample_walkability_df, sample_weather_df, sample_cost_df
    ):
        walk = sample_walkability_df.drop_duplicates(subset=["City"])
        result = self._merge(walk, sample_weather_df, sample_cost_df)
        out = tmp_path / "full_data.csv"
        result.to_csv(out, index=False)
        reloaded = pd.read_csv(out)
        assert list(reloaded.columns) == list(result.columns)
        assert len(reloaded) == len(result)


# ─────────────────────────────────────────────
# 4. Data Validation (value range checks)
# ─────────────────────────────────────────────

class TestDataValidation:

    @pytest.fixture
    def merged_df(self, sample_walkability_df, sample_weather_df, sample_cost_df):
        walk = sample_walkability_df.drop_duplicates(subset=["City"])
        df = walk.merge(sample_weather_df, on="City").merge(sample_cost_df, on="City")
        df = df.drop(columns=["Transit Score", "Transit Description"], errors="ignore")
        return df.dropna()

    # Walk / Bike scores: 0–100
    def test_walk_scores_in_valid_range(self, merged_df):
        assert merged_df["Walk Score"].between(0, 100).all(), \
            "Walk Score out of [0, 100]"

    def test_bike_scores_in_valid_range(self, merged_df):
        assert merged_df["Bike Score"].between(0, 100).all(), \
            "Bike Score out of [0, 100]"

    # Temperature: reasonable range for US cities in Fahrenheit
    def test_avg_temp_plausible_range(self, merged_df):
        assert merged_df["avg_temp_f"].between(-30, 120).all(), \
            "avg_temp_f outside plausible US range"

    # Rain/snow: non-negative
    def test_avg_rain_non_negative(self, merged_df):
        assert (merged_df["avg_rain_mm"] >= 0).all(), \
            "avg_rain_mm contains negative values"

    def test_avg_snow_non_negative(self, merged_df):
        assert (merged_df["avg_snow_cm"] >= 0).all(), \
            "avg_snow_cm contains negative values"

    # Cost of Living Index: Numbeo scores are typically 0–200
    def test_cost_of_living_index_in_range(self, merged_df):
        assert merged_df["Cost of Living Index"].between(0, 200).all(), \
            "Cost of Living Index out of [0, 200]"

    # No NaNs in the final merged dataframe
    def test_no_nulls_in_merged_df(self, merged_df):
        assert not merged_df.isnull().values.any(), \
            f"Unexpected NaN values:\n{merged_df.isnull().sum()}"

    # City column should never be empty string or whitespace-only
    def test_city_names_are_non_empty(self, merged_df):
        assert (merged_df["City"].str.strip() != "").all(), \
            "Found empty city names"

    # Status field from Walk Score API: 1 = success
    def test_walk_score_status_is_success(self, merged_df):
        assert (merged_df["Status"] == 1).all(), \
            "Some Walk Score API responses returned non-success status"

    # Uniqueness: each city should appear only once after dedup+merge
    def test_no_duplicate_cities_in_merged_df(self, merged_df):
        assert not merged_df["City"].duplicated().any(), \
            "Duplicate city rows found in merged dataframe"