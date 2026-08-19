from app.core.crypto import decrypt_secret, encrypt_secret, rotate_blob


def test_encrypt_roundtrip() -> None:
    blob = encrypt_secret('{"refresh":"tok"}', "master-secret-value-for-tests")
    assert decrypt_secret(blob, "master-secret-value-for-tests") == '{"refresh":"tok"}'
    assert blob[0] == 1


def test_rotation() -> None:
    blob = encrypt_secret("alpha", "master-secret-value-for-tests", version=1)
    rotated = rotate_blob(blob, "master-secret-value-for-tests", new_version=1)
    assert decrypt_secret(rotated, "master-secret-value-for-tests") == "alpha"
