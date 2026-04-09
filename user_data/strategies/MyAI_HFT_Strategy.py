import logging
from functools import reduce

import talib.abstract as ta
from pandas import DataFrame
from technical import qtpylib

from freqtrade.strategy import IStrategy


logger = logging.getLogger(__name__)


class MyAI_HFT_Strategy(IStrategy):
    """
    FreqAI baseline strategy for 1m futures scalping.
    This is intended for research/dry-run first, then iterative hardening.
    """

    minimal_roi = {"0": 0.012, "8": 0.006, "20": 0.002, "45": 0}
    stoploss = -0.012
    use_exit_signal = True
    process_only_new_candles = True
    startup_candle_count: int = 300
    can_short = True

    # Tunable thresholds for quick iteration.
    entry_std_multiplier = 1.35
    min_confidence_score = 1.1
    min_volatility = 0.0004
    max_volatility = 0.012

    plot_config = {
        "main_plot": {},
        "subplots": {
            "prediction": {"&-s_close": {"color": "blue"}},
            "target_roi": {"target_roi": {"color": "brown"}, "sell_roi": {"color": "orange"}},
            "confidence": {"pred_zscore": {"color": "green"}, "do_predict": {"color": "black"}},
        },
    }

    def feature_engineering_expand_all(
        self, dataframe: DataFrame, period: int, metadata: dict, **kwargs
    ) -> DataFrame:
        dataframe["%-rsi-period"] = ta.RSI(dataframe, timeperiod=period)
        dataframe["%-mfi-period"] = ta.MFI(dataframe, timeperiod=period)
        dataframe["%-adx-period"] = ta.ADX(dataframe, timeperiod=period)
        dataframe["%-ema-period"] = ta.EMA(dataframe, timeperiod=period)
        dataframe["%-roc-period"] = ta.ROC(dataframe, timeperiod=period)
        dataframe["%-atr-period"] = ta.ATR(dataframe, timeperiod=period) / dataframe["close"]

        bollinger = qtpylib.bollinger_bands(
            qtpylib.typical_price(dataframe), window=period, stds=2.0
        )
        dataframe["%-bb_width-period"] = (
            (bollinger["upper"] - bollinger["lower"]) / bollinger["mid"]
        )
        return dataframe

    def feature_engineering_expand_basic(
        self, dataframe: DataFrame, metadata: dict, **kwargs
    ) -> DataFrame:
        candle_range = (dataframe["high"] - dataframe["low"]).replace(0, 1e-9)
        candle_body = (dataframe["close"] - dataframe["open"]).abs()

        dataframe["%-pct-change"] = dataframe["close"].pct_change()
        dataframe["%-raw_volume"] = dataframe["volume"]
        dataframe["%-raw_price"] = dataframe["close"]
        dataframe["%-candle_body_ratio"] = candle_body / candle_range
        dataframe["%-upper_wick_ratio"] = (
            (dataframe["high"] - dataframe[["open", "close"]].max(axis=1)) / candle_range
        )
        dataframe["%-lower_wick_ratio"] = (
            (dataframe[["open", "close"]].min(axis=1) - dataframe["low"]) / candle_range
        )
        return dataframe

    def feature_engineering_standard(
        self, dataframe: DataFrame, metadata: dict, **kwargs
    ) -> DataFrame:
        dataframe["%-day_of_week"] = dataframe["date"].dt.dayofweek
        dataframe["%-hour_of_day"] = dataframe["date"].dt.hour
        return dataframe

    def set_freqai_targets(self, dataframe: DataFrame, metadata: dict, **kwargs) -> DataFrame:
        horizon = self.freqai_info["feature_parameters"]["label_period_candles"]
        dataframe["&-s_close"] = (
            dataframe["close"].shift(-horizon).rolling(horizon).mean() / dataframe["close"] - 1
        )
        return dataframe

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        self.freqai_info = self.config["freqai"]
        dataframe = self.freqai.start(dataframe, metadata, self)

        if "&-s_close_mean" in dataframe.columns and "&-s_close_std" in dataframe.columns:
            std = dataframe["&-s_close_std"].abs().clip(lower=1e-6)
            dataframe["target_roi"] = dataframe["&-s_close_mean"] + std * self.entry_std_multiplier
            dataframe["sell_roi"] = dataframe["&-s_close_mean"] - std * self.entry_std_multiplier
            dataframe["pred_zscore"] = (
                (dataframe["&-s_close"] - dataframe["&-s_close_mean"]).abs() / std
            )
        else:
            rolling_mean = dataframe["&-s_close"].rolling(50).mean().fillna(0)
            rolling_std = dataframe["&-s_close"].rolling(50).std().abs().clip(lower=1e-6)
            dataframe["target_roi"] = rolling_mean + rolling_std
            dataframe["sell_roi"] = rolling_mean - rolling_std
            dataframe["pred_zscore"] = ((dataframe["&-s_close"] - rolling_mean).abs() / rolling_std)

        dataframe["micro_volatility"] = dataframe["close"].pct_change().rolling(20).std().fillna(0)
        return dataframe

    def populate_entry_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        required_columns = {
            "do_predict",
            "&-s_close",
            "target_roi",
            "sell_roi",
            "pred_zscore",
            "micro_volatility",
        }
        if not required_columns.issubset(df.columns):
            return df

        enter_long_conditions = [
            df["do_predict"] == 1,
            df["&-s_close"] > df["target_roi"],
            df["pred_zscore"] > self.min_confidence_score,
            df["micro_volatility"] > self.min_volatility,
            df["micro_volatility"] < self.max_volatility,
        ]
        if enter_long_conditions:
            df.loc[
                reduce(lambda x, y: x & y, enter_long_conditions), ["enter_long", "enter_tag"]
            ] = (1, "freqai_long")

        enter_short_conditions = [
            df["do_predict"] == 1,
            df["&-s_close"] < df["sell_roi"],
            df["pred_zscore"] > self.min_confidence_score,
            df["micro_volatility"] > self.min_volatility,
            df["micro_volatility"] < self.max_volatility,
        ]
        if enter_short_conditions:
            df.loc[
                reduce(lambda x, y: x & y, enter_short_conditions), ["enter_short", "enter_tag"]
            ] = (1, "freqai_short")
        return df

    def populate_exit_trend(self, df: DataFrame, metadata: dict) -> DataFrame:
        required_columns = {"do_predict", "&-s_close", "target_roi", "sell_roi", "pred_zscore"}
        if not required_columns.issubset(df.columns):
            return df

        exit_long_conditions = [
            df["do_predict"] == 1,
            (df["&-s_close"] < df["sell_roi"] * 0.2) | (df["pred_zscore"] < 0.25),
        ]
        if exit_long_conditions:
            df.loc[reduce(lambda x, y: x & y, exit_long_conditions), "exit_long"] = 1

        exit_short_conditions = [
            df["do_predict"] == 1,
            (df["&-s_close"] > df["target_roi"] * 0.2) | (df["pred_zscore"] < 0.25),
        ]
        if exit_short_conditions:
            df.loc[reduce(lambda x, y: x & y, exit_short_conditions), "exit_short"] = 1
        return df

    def confirm_trade_entry(
        self,
        pair: str,
        order_type: str,
        amount: float,
        rate: float,
        time_in_force: str,
        current_time,
        entry_tag,
        side: str,
        **kwargs,
    ) -> bool:
        df, _ = self.dp.get_analyzed_dataframe(pair, self.timeframe)
        if df.empty:
            return True
        last_candle = df.iloc[-1].squeeze()

        max_slippage = 0.0015
        if side == "long" and rate > (last_candle["close"] * (1 + max_slippage)):
            return False
        if side == "short" and rate < (last_candle["close"] * (1 - max_slippage)):
            return False
        return True
