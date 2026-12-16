"""Calculs indépendants des seuils et des transactions, sans données externes."""

import numpy as np
import pandas as pd
import pytest

from memoire2.portfolio import equal_weight_returns, long_short_returns, quantile_weights


def test_boundary_ties_share_only_the_remaining_slots():
    # Deux places par côté. A est seul en tête. B, C et D se partagent la deuxième place.
    scores = pd.Series([9, 8, 8, 8, 6, 5, 4, 3, 3, 2, np.nan], index=list("ABCDEFGHIJK"))
    expected = pd.Series([1 / 2, 1 / 6, 1 / 6, 1 / 6, 0, 0, 0, -1 / 4, -1 / 4, -1 / 2, 0], index=scores.index)
    pd.testing.assert_series_equal(quantile_weights(scores), expected)
    reverse = quantile_weights(scores.iloc[::-1]).reindex(scores.index)
    pd.testing.assert_series_equal(reverse, expected)


def test_overlapping_ties_are_netted_before_trading():
    # La place restante à l'achat et celle à la vente portent sur les huit mêmes titres.
    scores = pd.DataFrame([[2] + [1] * 8 + [0]])
    realized = pd.DataFrame([[0.10] + [0.50] * 8 + [-0.02]])
    row = long_short_returns(scores, realized).iloc[0]
    assert row.n_long == row.n_short == 1
    assert row.turnover == pytest.approx(1.0)
    assert row.gross == pytest.approx(0.06)
    assert row.net == pytest.approx(0.059)


def test_long_short_rebalances_on_net_assets_not_absolute_exposure():
    # Capital de 100. Achat de 100 et vente de 100, frais de 2.
    # Après un mois, positions de +120 et -110, trésorerie de 98, actif net de 108.
    scores = pd.DataFrame([[2, 1], [2, 1], [1, 1]], columns=["A", "B"])
    realized = pd.DataFrame([[0.2, 0.1], [0, 0], [0, 0]], columns=["A", "B"])
    result = long_short_returns(scores, realized, fee=0.01)
    # Au deuxième mois, ventes de 12 et rachats de 2. Au troisième, liquidation des deux côtés.
    assert result.turnover.tolist() == pytest.approx([2, 14 / 108, 216 / 107.86])
    assert result.net.tolist() == pytest.approx([0.08, -0.14 / 108, -2.16 / 107.86])
    assert 100 * (1 + result.net).prod() == pytest.approx(105.70)


def test_equal_weight_pays_to_open_and_rebalance():
    # Capital de 100. Après un mois, deux positions de 60 et 40, un dollar de frais.
    # Avec 99 d'actif net, la cible par titre devient 49,50. Échanges de 10,50 + 9,50.
    realized = pd.DataFrame([[0.2, -0.2], [0.1, 0.1]], columns=["A", "B"])
    result = equal_weight_returns(realized, fee=0.01)
    assert result.turnover.tolist() == pytest.approx([1, 20 / 99])
    assert result.gross.tolist() == pytest.approx([0.0, 0.1])
    assert result.net.tolist() == pytest.approx([-0.01, (9.90 - 0.20) / 99])
    assert 100 * (1 + result.net).prod() == pytest.approx(108.70)
    assert (result.n_long == 2).all() and (result.n_short == 0).all()


def test_same_returns_under_permutation_and_alignment():
    scores = pd.DataFrame([[1, 1, 0, -1, -1], [1, 2, 2, 0, -1]], columns=list("ABCDE"))
    realized = pd.DataFrame([[0.1, -0.1, 0, 0.3, 0.4], [0.01, 0, 0.02, 0.1, 0.3]], columns=scores.columns)
    expected = long_short_returns(scores, realized)
    changed = long_short_returns(scores.iloc[:, ::-1], realized[list("CDEAB")])
    pd.testing.assert_frame_equal(changed, expected, check_exact=True)


def test_disjoint_validation_blocks_start_with_cash():
    dates = pd.to_datetime(["2020-01-01", "2020-02-01", "2020-04-01"])
    realized = pd.DataFrame(0.0, index=dates, columns=["A", "B"])
    scores = pd.DataFrame([[1, -1]] * 3, index=dates, columns=realized.columns)
    assert long_short_returns(scores, realized, fee=0).turnover.tolist() == pytest.approx([2, 0, 2])
    assert equal_weight_returns(realized, fee=0).turnover.tolist() == pytest.approx([1, 0, 1])


def test_missing_return_for_an_open_position_cannot_be_ignored():
    realized = pd.DataFrame([[0.10, np.nan]])
    with pytest.raises(ValueError, match="rendement"):
        equal_weight_returns(realized)
    with pytest.raises(ValueError, match="rendement"):
        long_short_returns(pd.DataFrame([[1, -1]]), realized)


def test_bankruptcy_does_not_produce_synthetic_returns():
    with pytest.raises(ValueError, match="actif net"):
        long_short_returns(pd.DataFrame([[1, -1]]), pd.DataFrame([[0, 1.25]]))
