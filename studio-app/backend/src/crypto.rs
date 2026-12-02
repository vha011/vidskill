//! Mã hoá phía client cho Thin Server (Phase 3B, Lớp 3 của plan).
//!
//! Khớp đúng định dạng của `vidskill-server/app/crypto.py`:
//! * Session key được bọc bằng AES-256-GCM với khoá `SHA256(activation_key)`,
//!   gói dạng base64(nonce 12 byte || ciphertext || tag).
//! * Skill được mã hoá bằng AES-256-GCM với session key; server trả
//!   field `ciphertext` dạng base64(nonce 12 byte || ciphertext || tag)
//!   — cùng định dạng gói của `aes_encrypt`/`aes_decrypt` phía server,
//!   KHÔNG có field `nonce` riêng.
//! Mọi khoá/giải mã chỉ sống trong RAM và được `zeroize` khi hết dùng;
//! tuyệt đối không ghi skill hay session key xuống ổ đĩa.

use aes_gcm::aead::{Aead, KeyInit};
use aes_gcm::{Aes256Gcm, Key, Nonce};
use base64::{engine::general_purpose::STANDARD, Engine};
use sha2::{Digest, Sha256};
use zeroize::Zeroizing;

fn b64_decode(s: &str) -> Result<Vec<u8>, String> {
    STANDARD.decode(s.trim()).map_err(|e| format!("base64 không hợp lệ: {e}"))
}

fn aes_gcm_decrypt(key: &[u8], nonce: &[u8], ciphertext: &[u8]) -> Result<Zeroizing<Vec<u8>>, String> {
    if key.len() != 32 {
        return Err(format!("khoá AES phải 32 byte, nhận {}", key.len()));
    }
    if nonce.len() != 12 {
        return Err(format!("nonce phải 12 byte, nhận {}", nonce.len()));
    }
    let cipher = Aes256Gcm::new(Key::<Aes256Gcm>::from_slice(key));
    let plain = cipher
        .decrypt(Nonce::from_slice(nonce), ciphertext)
        .map_err(|_| "giải mã AES-GCM thất bại (sai khoá hoặc dữ liệu hỏng)".to_string())?;
    Ok(Zeroizing::new(plain))
}

/// Mở gói session key từ phản hồi `/auth/activate`.
pub fn unwrap_session_key(activation_key: &str, wrapped_b64: &str) -> Result<Zeroizing<Vec<u8>>, String> {
    let wrapped = b64_decode(wrapped_b64)?;
    if wrapped.len() <= 12 {
        return Err("session_key_wrapped quá ngắn".to_string());
    }
    let wrap_key = Zeroizing::new(Sha256::digest(activation_key.as_bytes()).to_vec());
    let key = aes_gcm_decrypt(&wrap_key, &wrapped[..12], &wrapped[12..])?;
    if key.len() != 32 {
        return Err(format!("session key phải 32 byte, nhận {}", key.len()));
    }
    Ok(key)
}

/// Giải mã nội dung skill từ phản hồi `/skill`. Server đóng gói
/// `ciphertext` = base64(nonce 12 byte || ciphertext || tag) nên tách
/// 12 byte đầu làm nonce — khớp `crypto.aes_decrypt` phía server.
/// Kết quả là `Zeroizing<String>` để bản rõ tự bị xoá khỏi RAM khi
/// ra khỏi scope.
pub fn decrypt_skill(session_key: &[u8], packed_b64: &str) -> Result<Zeroizing<String>, String> {
    let raw = b64_decode(packed_b64)?;
    if raw.len() <= 12 {
        return Err("ciphertext skill quá ngắn".to_string());
    }
    let plain = aes_gcm_decrypt(session_key, &raw[..12], &raw[12..])?;
    let text = String::from_utf8(plain.to_vec()).map_err(|_| "skill giải mã không phải UTF-8".to_string())?;
    Ok(Zeroizing::new(text))
}

#[cfg(test)]
mod tests {
    use super::*;
    use aes_gcm::aead::OsRng;
    use aes_gcm::aead::rand_core::RngCore;

    fn encrypt(key: &[u8], nonce: &[u8], plain: &[u8]) -> Vec<u8> {
        let cipher = Aes256Gcm::new(Key::<Aes256Gcm>::from_slice(key));
        cipher.encrypt(Nonce::from_slice(nonce), plain).unwrap()
    }

    #[test]
    fn unwrap_va_decrypt_khop_dinh_dang_server() {
        // Dựng gói giống hệt server Python: wrap = b64(nonce || AESGCM(SHA256(key)).encrypt(session_key))
        let activation_key = "VS1.test-activation-key";
        let session_key: [u8; 32] = std::array::from_fn(|i| (i * 7 + 3) as u8);
        let wrap_key = Sha256::digest(activation_key.as_bytes());
        let mut nonce = [0u8; 12];
        OsRng.fill_bytes(&mut nonce);
        let ct = encrypt(&wrap_key, &nonce, &session_key);
        let mut wrapped = nonce.to_vec();
        wrapped.extend_from_slice(&ct);
        let wrapped_b64 = STANDARD.encode(&wrapped);

        let got = unwrap_session_key(activation_key, &wrapped_b64).unwrap();
        assert_eq!(got.as_slice(), &session_key);

        // Skill: server gói base64(nonce || ct) trong field ciphertext
        let skill_text = "# SKILL\nNội dung bí mật — không ghi ra đĩa.";
        let mut nonce2 = [0u8; 12];
        OsRng.fill_bytes(&mut nonce2);
        let ct2 = encrypt(&session_key, &nonce2, skill_text.as_bytes());
        let mut packed = nonce2.to_vec();
        packed.extend_from_slice(&ct2);
        let plain = decrypt_skill(&got, &STANDARD.encode(packed)).unwrap();
        assert_eq!(plain.as_str(), skill_text);
    }

    #[test]
    fn sai_activation_key_thi_unwrap_that_bai() {
        let session_key = [9u8; 32];
        let wrap_key = Sha256::digest(b"key-dung");
        let nonce = [1u8; 12];
        let ct = encrypt(&wrap_key, &nonce, &session_key);
        let mut wrapped = nonce.to_vec();
        wrapped.extend_from_slice(&ct);
        let wrapped_b64 = STANDARD.encode(&wrapped);
        assert!(unwrap_session_key("key-sai", &wrapped_b64).is_err());
    }

    #[test]
    fn ciphertext_bi_sua_thi_decrypt_that_bai() {
        let key = [5u8; 32];
        let nonce = [2u8; 12];
        let mut ct = encrypt(&key, &nonce, b"abc");
        let last = ct.len() - 1;
        ct[last] ^= 0xFF;
        let mut packed = nonce.to_vec();
        packed.extend_from_slice(&ct);
        assert!(decrypt_skill(&key, &STANDARD.encode(packed)).is_err());
    }
}
