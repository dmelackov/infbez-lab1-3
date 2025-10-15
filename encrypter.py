from windows.generated_def import winstructs
from windows import winproxy

def rc4_encrypt_decrypt_file(password, input_bytes, encrypt=True):
    # Получаем контекст криптопровайдера
    hprov = winstructs.HCRYPTPROV()
    winproxy.CryptAcquireContextW(
        hprov, 
        None, 
        None, 
        winstructs.PROV_RSA_FULL, 
        winstructs.CRYPT_VERIFYCONTEXT
    )
    
    # Создаем хеш-объект SHA1
    hhash = winstructs.HCRYPTHASH()
    winproxy.CryptCreateHash(hprov, winstructs.CALG_SHA1, None, 0, hhash)
    
    # Хешируем пароль
    winproxy.CryptHashData(hhash, password.encode("utf-8"), len(password.encode("utf-8")))

    # Генерируем ключ из хеша
    hkey = winstructs.HCRYPTKEY()
    winproxy.CryptDeriveKey(hprov, winstructs.CALG_RC4, hhash, 0, hkey)
    
    # Читаем файл
    data = input_bytes
    
    # Вычисляем размер буфера (для шифрования добавляем padding)
    buf_size = len(data) 
    buffer = winstructs.BYTE * buf_size
    pbuffer = buffer.from_buffer_copy(data)
    
    # Указываем реальный размер данных
    pdw_len = winstructs.DWORD(len(data))
    
    if encrypt:
        winproxy.CryptEncrypt(hkey, None, True, 0, pbuffer, pdw_len, buf_size)
    else:
        winproxy.CryptDecrypt(hkey, None, True, 0, pbuffer, pdw_len)
    
    output_bytes = bytes(pbuffer)[:pdw_len.value]
    
    # Освобождаем ресурсы
    winproxy.CryptDestroyKey(hkey)
    winproxy.CryptDestroyHash(hhash)
    winproxy.CryptReleaseContext(hprov, 0)

    return output_bytes
