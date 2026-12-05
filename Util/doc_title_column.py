#.SYNOPSIS
#    Displays the document metadata in the Caja file manager List View.
#.DESCRIPTION
#    Browses the directory tree and saves the content of each folder to a file
#    named _nIndex.txt. Every entry is prefixed with the characters '\','TAB'.
#.PARAMETER TargetDirectory
#    Takes second argument of the command line as the begining of
#    the directory tree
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
#      sudo apt update
#      sudo apt install python3-caja python3-pypdf python3-docx
#.NOTES
#    Date:    2026-12-05
#    Version: %VERSION-HASH%

import os
import urllib.parse
import zipfile
import xml.etree.ElementTree as ET
from gi.repository import GObject, Caja
from pypdf import PdfReader
import docx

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
            if ext == '.pdf' or mime == 'application/pdf':
                reader = PdfReader(filepath)
                if reader.metadata and reader.metadata.title:
                    title = str(reader.metadata.title).strip()

            elif ext == '.docx' or mime == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
                doc = docx.Document(filepath)
                if doc.core_properties.title:
                    title = str(doc.core_properties.title).strip()

            elif ext == '.odt' or mime == 'application/vnd.oasis.opendocument.text':
                with zipfile.ZipFile(filepath, 'r') as z:
                    if 'meta.xml' in z.namelist():
                        xml_data = z.read('meta.xml')
                        root = ET.fromstring(xml_data)
                        for elem in root.iter():
                            if elem.tag.endswith('}title') or elem.tag == 'title':
                                if elem.text:
                                    title = elem.text.strip()
                                    break
        except Exception as e:
            print(f"[doc_title_column] Error reading {filepath}: {e}")

        file.add_string_attribute('doc_title', title)

