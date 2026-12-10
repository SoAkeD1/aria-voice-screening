from core.hr_auth import add_user_to_env, hash_password, parse_users, verify_password


def test_adds_login_and_secret_and_keeps_other_lines():
    env = "GEMINI_API_KEY=abc\nDAILY_CALL_BUDGET_USD=4\n"
    out = add_user_to_env(env, "Me@Example.com", hash_password("correct horse 1"))
    assert "GEMINI_API_KEY=abc" in out and "DAILY_CALL_BUDGET_USD=4" in out
    line = next(ln for ln in out.splitlines() if ln.startswith("HR_USERS="))
    users = parse_users(line.partition("=")[2])
    assert verify_password("correct horse 1", users["me@example.com"])
    secret = next(ln for ln in out.splitlines() if ln.startswith("SESSION_SECRET="))
    assert len(secret.partition("=")[2]) >= 32


def test_replaces_same_email_keeps_others_and_existing_secret():
    env = "HR_USERS=a@x.com=scrypt$1$2,me@x.com=scrypt$3$4\nSESSION_SECRET=" + "s" * 40 + "\n"
    out = add_user_to_env(env, "me@x.com", "scrypt$5$6")
    users = parse_users(
        next(ln for ln in out.splitlines() if ln.startswith("HR_USERS=")).partition("=")[2]
    )
    assert users == {"a@x.com": "scrypt$1$2", "me@x.com": "scrypt$5$6"}
    assert "SESSION_SECRET=" + "s" * 40 in out
    assert out.count("HR_USERS=") == 1 and out.count("SESSION_SECRET=") == 1
