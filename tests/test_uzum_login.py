"""Autoslot avto-login (OAuth password grant) testlari — tarmoqsiz (urlopen mock).

Tekshiradi: creds yo'q → skip; OAuth muvaffaqiyat → token "Bearer "+DB'ga
saqlanadi; keyingi 23:00 gacha hisob-kitob.
"""
from __future__ import annotations

import io
import json

import app.core.uzum_login as ul


class _FakeResp:
    def __init__(self, payload):
        self._b = json.dumps(payload).encode()

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_no_credentials_skips(monkeypatch):
    monkeypatch.setattr(ul, "UZUM_LOGIN", "")
    monkeypatch.setattr(ul, "UZUM_PASSWORD", "")
    assert ul.has_credentials() is False
    assert ul.auto_login() is False


def test_auto_login_stores_bearer_token(monkeypatch):
    monkeypatch.setattr(ul, "UZUM_LOGIN", "998901234567")
    monkeypatch.setattr(ul, "UZUM_PASSWORD", "secret")
    monkeypatch.setattr(ul, "urlopen", lambda req, timeout=15: _FakeResp(
        {"access_token": "RAWTOKEN123", "expires_in": 3600}))
    saved = {}
    monkeypatch.setattr(ul.auth_helpers, "set_admin_token", lambda t: saved.update(tok=t))

    assert ul.auto_login() is True
    # "Bearer " prefiksi qo'shilishi kerak
    assert saved["tok"] == "Bearer RAWTOKEN123"


def test_auto_login_already_bearer_not_double_prefixed(monkeypatch):
    monkeypatch.setattr(ul, "UZUM_LOGIN", "x")
    monkeypatch.setattr(ul, "UZUM_PASSWORD", "y")
    monkeypatch.setattr(ul, "urlopen", lambda req, timeout=15: _FakeResp(
        {"access_token": "Bearer ALREADY"}))
    saved = {}
    monkeypatch.setattr(ul.auth_helpers, "set_admin_token", lambda t: saved.update(tok=t))
    assert ul.auto_login() is True
    assert saved["tok"] == "Bearer ALREADY"


def test_auto_login_no_token_in_response(monkeypatch):
    monkeypatch.setattr(ul, "UZUM_LOGIN", "x")
    monkeypatch.setattr(ul, "UZUM_PASSWORD", "y")
    monkeypatch.setattr(ul, "urlopen", lambda req, timeout=15: _FakeResp({"error": "bad_creds"}))
    assert ul.auto_login() is False


def test_seconds_until_next_is_positive_and_within_day():
    s = ul._seconds_until_next(23)
    assert 0 < s <= 24 * 3600
