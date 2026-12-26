import os
import io
import gspread
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaFileUpload

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials as OAuthCreds
from google_auth_oauthlib.flow import InstalledAppFlow

class GoogleCloudManager:
    def __init__(self, credentials_path='credentials.json', token_path='token.json'):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        self.sheet_client = None
        self.drive_service = None
        
        # KENDİ TABLO ID'N:
        self.spreadsheet_id = 'BURAYA_TABLO_ID_YAZIN' 

    def connect(self):
        if not os.path.exists(self.credentials_path):
            print(f"HATA: '{self.credentials_path}' dosyası bulunamadı!")
            return False
            
        creds = None
        try:
            if os.path.exists(self.token_path):
                creds = OAuthCreds.from_authorized_user_file(self.token_path, self.scopes)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(self.credentials_path, self.scopes)
                    creds = flow.run_local_server(port=0)
                
                with open(self.token_path, 'w') as token:
                    token.write(creds.to_json())
            
            self.sheet_client = gspread.authorize(creds)
            self.drive_service = build('drive', 'v3', credentials=creds)
            return True
        except Exception as e:
            print(f"Bağlantı sırasında bir hata oluştu: {e}")
            return False

    def get_all_memories(self):
        if not self.sheet_client: return []
        try:
            sheet = self.sheet_client.open_by_key(self.spreadsheet_id).sheet1
            return sheet.get_all_records()
        except Exception as e:
            print(f"Tablo okunurken hata oluştu: {e}")
            return []

    def download_image(self, file_name, save_directory):
        if not self.drive_service: return None
        try:
            query = f"name='{file_name}' and trashed=false"
            results = self.drive_service.files().list(q=query, fields="files(id, name)").execute()
            items = results.get('files', [])
            if not items: return None

            file_id = items[0]['id']
            save_path = os.path.join(save_directory, file_name)

            request = self.drive_service.files().get_media(fileId=file_id)
            fh = io.FileIO(save_path, 'wb')
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
            return save_path
        except Exception:
            return None

    def upload_memory(self, file_path, note_text, photo_date, kilit_durumu, kilit_tarihi, music_path, album_cover_path):
        if not self.drive_service or not self.sheet_client:
            return False, "API'ye bağlı değil."
        
        try:
            folder_id = None
            query = "name='Hediye_Uygulamasi' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            results = self.drive_service.files().list(q=query, fields="files(id)").execute()
            items = results.get('files', [])
            
            if items: folder_id = items[0]['id']
            else: return False, "HATA: 'Hediye_Uygulamasi' klasörü Drive'da bulunamadı!"
            
            # 1. Resmi Yükle
            file_name = os.path.basename(file_path)
            file_metadata = {'name': file_name, 'parents': [folder_id]}
            media = MediaFileUpload(file_path, resumable=True)
            self.drive_service.files().create(body=file_metadata, media_body=media, fields='id').execute()

            # 2. Müzik Varsa Yükle
            music_name = ""
            if music_path:
                music_name = os.path.basename(music_path)
                music_metadata = {'name': music_name, 'parents': [folder_id]}
                music_media = MediaFileUpload(music_path, resumable=True)
                self.drive_service.files().create(body=music_metadata, media_body=music_media, fields='id').execute()

            # 3. Albüm Kapağı Varsa Yükle
            album_cover_name = ""
            if album_cover_path:
                album_cover_name = os.path.basename(album_cover_path)
                cover_metadata = {'name': album_cover_name, 'parents': [folder_id]}
                cover_media = MediaFileUpload(album_cover_path, resumable=True)
                self.drive_service.files().create(body=cover_metadata, media_body=cover_media, fields='id').execute()
            
            # 4. E-Tabloya Satır Ekle
            sheet = self.sheet_client.open_by_key(self.spreadsheet_id).sheet1
            records = sheet.get_all_records()
            new_id = len(records) + 1
            
            # Sütun sırası: ID, Resim_Adi, Tarih, Not, Kilitli_Mi, Acilis_Tarihi, Muzik_Adi, Album_Kapagi
            new_row = [new_id, file_name, photo_date, note_text, kilit_durumu, kilit_tarihi, music_name, album_cover_name]
            sheet.append_row(new_row)
            
            return True, "Başarıyla Yüklendi!"
        except Exception as e:
            return False, f"Beklenmeyen Hata: {e}"
            
    def delete_drive_file(self, file_name):
        """Dosyayı Google Drive'dan tamamen siler."""
        if not file_name or not self.drive_service: return
        try:
            query = f"name='{file_name}' and trashed=false"
            results = self.drive_service.files().list(q=query, fields="files(id)").execute()
            items = results.get('files', [])
            for item in items:
                self.drive_service.files().delete(fileId=item['id']).execute()
        except Exception as e:
            print(f"Drive Silme Hatası: {e}")

    def delete_memory(self, memory_id):
        """Verilen ID'ye sahip anıyı E-Tablodan ve içeriklerini Drive'dan siler."""
        try:
            sheet = self.sheet_client.open_by_key(self.spreadsheet_id).sheet1
            records = sheet.get_all_records()
            row_index = None
            memory_data = None
            
            for i, record in enumerate(records):
                if str(record.get('ID', '')) == str(memory_id):
                    row_index = i + 2 # Header 1, Index 0 = Satır 2
                    memory_data = record
                    break
            
            if not row_index:
                return False, "Kayıt bulunamadı."
            
            # Drive'daki eski dosyaları sil
            if memory_data.get('Resim_Adi'): self.delete_drive_file(memory_data['Resim_Adi'])
            if memory_data.get('Muzik_Adi'): self.delete_drive_file(memory_data['Muzik_Adi'])
            if memory_data.get('Album_Kapagi'): self.delete_drive_file(memory_data['Album_Kapagi'])
            
            # Satırı E-Tablodan sil
            sheet.delete_row(row_index)
            return True, "Başarıyla silindi."
        except Exception as e:
            return False, f"Hata: {e}"

    def edit_memory(self, memory_id, old_data, file_path, note_text, photo_date, kilit_durumu, kilit_tarihi, music_path, album_cover_path):
        """Var olan bir anıyı günceller, yeni dosya seçildiyse eskilerini Drive'dan siler."""
        try:
            folder_id = None
            query = "name='Hediye_Uygulamasi' and mimeType='application/vnd.google-apps.folder' and trashed=false"
            results = self.drive_service.files().list(q=query, fields="files(id)").execute()
            items = results.get('files', [])
            if items: folder_id = items[0]['id']
            else: return False, "HATA: Klasör bulunamadı!"

            # 1. Fotoğraf Güncellemesi
            file_name = old_data.get('Resim_Adi', '')
            if file_path:
                if file_name: self.delete_drive_file(file_name)
                file_name = os.path.basename(file_path)
                media = MediaFileUpload(file_path, resumable=True)
                self.drive_service.files().create(body={'name': file_name, 'parents': [folder_id]}, media_body=media, fields='id').execute()

            # 2. Müzik Güncellemesi
            music_name = old_data.get('Muzik_Adi', '')
            if music_path:
                if music_name: self.delete_drive_file(music_name)
                music_name = os.path.basename(music_path)
                media = MediaFileUpload(music_path, resumable=True)
                self.drive_service.files().create(body={'name': music_name, 'parents': [folder_id]}, media_body=media, fields='id').execute()

            # 3. Albüm Kapağı Güncellemesi
            album_cover_name = old_data.get('Album_Kapagi', '')
            if album_cover_path:
                if album_cover_name: self.delete_drive_file(album_cover_name)
                album_cover_name = os.path.basename(album_cover_path)
                media = MediaFileUpload(album_cover_path, resumable=True)
                self.drive_service.files().create(body={'name': album_cover_name, 'parents': [folder_id]}, media_body=media, fields='id').execute()
            
            # 4. Tablodaki Satırı Güncelle
            sheet = self.sheet_client.open_by_key(self.spreadsheet_id).sheet1
            records = sheet.get_all_records()
            row_index = None
            for i, record in enumerate(records):
                if str(record.get('ID', '')) == str(memory_id):
                    row_index = i + 2
                    break
            
            if row_index:
                new_row = [memory_id, file_name, photo_date, note_text, kilit_durumu, kilit_tarihi, music_name, album_cover_name]
                sheet.update(f'A{row_index}:H{row_index}', [new_row])
            
            return True, "Başarıyla güncellendi."
        except Exception as e:
            return False, f"Beklenmeyen Hata: {e}"