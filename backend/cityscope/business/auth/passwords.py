from pwdlib import PasswordHash

USERNAME_MAX_LENGTH = 254
PASSWORD_MAX_LENGTH = 1024
PASSWORD_MIN_LENGTH = 15

password_hasher = PasswordHash.recommended()
