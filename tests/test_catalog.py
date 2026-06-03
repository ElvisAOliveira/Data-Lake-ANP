"""Testes do catálogo de séries (anp_lake.catalog)."""

from __future__ import annotations

import json

import pytest

from anp_lake import catalog


def test_list_series_nonempty():
    keys = catalog.list_series()
    assert keys, "catálogo não deve estar vazio"
    assert len(keys) == len(set(keys)), "chaves devem ser únicas"


def test_every_key_resolves():
    for key in catalog.list_series():
        d = catalog.get_descriptor(key)
        assert d.key == key
        assert d.reader and d.method and d.value_col
        assert d.date_col in ("periodo", "data")
        assert d.agg in ("sum", "mean")
        # data row-level deve marcar needs_aggregation
        if d.date_col == "data":
            assert d.needs_aggregation is True


def test_unknown_key_lists_valid():
    with pytest.raises(KeyError) as exc:
        catalog.get_descriptor("nao.existe")
    # a mensagem deve ajudar o agente listando chaves válidas
    assert "precos.gasolina_c" in str(exc.value)


def test_catalog_dict_json_serializable():
    d = catalog.catalog_dict()
    assert isinstance(d, list) and d
    payload = json.dumps(d)  # não deve levantar
    assert "key" in payload and "needs_aggregation" in payload
    for item in d:
        assert {"key", "label", "reader", "value_col", "agg"} <= set(item)


def test_labels_unique():
    labels = [d["label"] for d in catalog.catalog_dict()]
    assert len(labels) == len(set(labels)), "labels devem ser únicos no painel"
