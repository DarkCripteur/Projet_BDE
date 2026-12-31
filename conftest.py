import pytest


@pytest.fixture(autouse=True)
def mots_de_passe_rapides(settings):
    """Le vrai hachage est lent expres. Inutile de l'attendre a chaque test."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
