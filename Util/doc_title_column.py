#.SYNOPSIS
#    Displays the document metadata in the Caja file manager List View.
#.DESCRIPTION
#    Browses the working directory for ceratain file types and extracts
#    the embedded metadata title from them. The extracted title is displayed in
#    a new column in Caja's List View.
#    The supported file types are: .pdf, .docx, .odt, .jpg, .jpeg, .png, .tif,
#    .tiff, .webp, .mp3, .flac, .ogg, and .m4a.
#.EXAMPLE
#   Setup:
#   mkdir -p ~/.local/share/caja-python/extensions
#   cp doc_title_column.py ~/.local/share/caja-python/extensions/
#   - Restart Caja: 'caja -q' and run it again
#   - Switch to List View: click View > List
#   - Enable the column: click View > 'Visible Columns...' > 'Document Title'
#.NOTES
#    Requirements:
#    - package python3-caja allows Caja to run Python extensions and add custom columns
#    - library python3-pypdf to read .pdf files
#    - library python3-docx to read .docx files
#    - library python3-pil to read image files
#    - library python3-mutagen to read audio files
#      sudo apt update
#      sudo apt install python3-caja python3-pypdf python3-docx python3-pil
#.NOTES
#    Date:    2026-12-05
#    Version: %VERSION-HASH%

import os
import urllib.parse
import zipfile
import xml.etree.ElementTree as ET
from gi.repository import GObject, Caja
from pypdf import PdfReader
from PIL import Image   # Python Imaging Library (Pillow)
import docx
import mutagen # Mutagen library for reading Vorbis comments, ID3 and MP4 tags

# Converts a string or bytes to a clean UTF-8 string, removing null bytes and
# fixing encoding issues.
# Caja and GTK3 natively support UTF-8, but Pillow (PIL) often returns 
# ImageDescription (Tag 270) as a raw bytes object or misinterprets
# UTF-8 bytes as latin-1
def clean_utf8(val):
    if not val:
        return ""
    if isinstance(val, bytes):
        # Try UTF-8 first, then UTF-16LE (Windows XPTitle), then Latin-1
        for enc in ('utf-8', 'utf-16le', 'latin-1'):
            try:
                val = val.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            val = val.decode('utf-8', errors='replace')
    elif isinstance(val, str):
        # Fix strings that Pillow accidentally decoded as latin-1 instead of utf-8
        try:
            val = val.encode('latin-1').decode('utf-8')
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass

    # Remove null bytes and ensure valid UTF-8 for GTK/Pango
    return val.replace('\x00', '').encode('utf-8', errors='replace').decode('utf-8').strip()


# Caja extension class must inherit from GObject.GObject and implement the Caja extension interfaces.
# - Caja.ColumnProvider: Adds custom columns to Caja's List View.
# - Caja.InfoProvider: Attaches custom metadata attributes to files.
class DocumentTitleExtension(GObject.GObject, Caja.ColumnProvider, Caja.InfoProvider):
    def get_columns(self):
        return (
            Caja.Column(
                name="CajaPython::doc_title_column",
                attribute="doc_title",
                label="Document Title",
                description="Displays the embedded metadata title of documents"
            ),
        )

    def update_file_info(self, file):
        if file.get_uri_scheme() != 'file':
            return

        filepath = urllib.parse.unquote(file.get_uri()[7:])
        if not os.path.isfile(filepath):
            return

        ext = os.path.splitext(filepath)[1].lower()
        mime = file.get_mime_type()
        title = ""

        try:
            # Adobe Portable Document Format (.pdf)
            if ext == '.pdf' or mime == 'application/pdf':
                reader = PdfReader(filepath)
                if reader.metadata and reader.metadata.title:
                    title = clean_utf8(reader.metadata.title)

            # Microsoft Word Document (.docx)
            elif ext == '.docx' or mime == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
                doc = docx.Document(filepath)
                if doc.core_properties.title:
                    title = clean_utf8(doc.core_properties.title)

            # OpenDocument Text (.odt)
            elif ext == '.odt' or mime == 'application/vnd.oasis.opendocument.text':
                with zipfile.ZipFile(filepath, 'r') as z:
                    if 'meta.xml' in z.namelist():
                        xml_data = z.read('meta.xml')
                        root = ET.fromstring(xml_data)
                        for elem in root.iter():
                            if elem.tag.endswith('}title') or elem.tag == 'title':
                                if elem.text:
                                    title = clean_utf8(elem.text)
                                    break

            # Audio Formats (MP3, FLAC, OGG, Opus, M4A)
            elif ext in ('.mp3', '.flac', '.ogg', '.opus', '.m4a'):
                audio = mutagen.File(filepath, easy=True)
                if audio and 'title' in audio and audio['title']:
                    title = clean_utf8(audio['title'][0])

            # Image Formats (JPEG, PNG, TIFF, WebP)
            elif ext in ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.webp'):
                with Image.open(filepath) as img:
                    # Check PNG / WebP text chunks first
                    if isinstance(img.info, dict):
                        for key in ('Title', 'title', 'Description', 'ImageDescription'):
                            if key in img.info and img.info[key]:
                                title = clean_utf8(img.info[key])
                                break

                    # Check EXIF metadata
                    if not title:
                        exif = img.getexif()
                        if exif:
                            # Tag 270 is ImageDescription / Title
                            if exif.get(270):
                                title = clean_utf8(exif.get(270))
                            # Tag 40091 is XPTitle (Windows)
                            elif exif.get(40091):
                                raw_xp = exif.get(40091)
                                if isinstance(raw_xp, bytes):
                                    title = clean_utf8(raw_xp.decode('utf-16le', errors='ignore'))
                                else:
                                    title = clean_utf8(raw_xp)

        except Exception as e:
            print(f"[doc_title_column] Error reading {filepath}: {e}")

        file.add_string_attribute('doc_title', title)
