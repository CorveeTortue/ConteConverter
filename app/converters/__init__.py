"""Converters concrets de l'application.

Chaque module de converter doit être importé explicitement ici pour être
découvert par le registre (approche compatible PyInstaller) :

    from app.converters import monformat  # noqa: F401
"""

from app.converters import bmp_to_png  # noqa: F401
from app.converters import docx_to_jpeg  # noqa: F401
from app.converters import docx_to_jpg  # noqa: F401
from app.converters import docx_to_pdf  # noqa: F401
from app.converters import docx_to_txt  # noqa: F401
from app.converters import flac_to_mp3  # noqa: F401
from app.converters import flac_to_wav  # noqa: F401
from app.converters import gif_to_png  # noqa: F401
from app.converters import heic_to_jpg  # noqa: F401
from app.converters import heic_to_png  # noqa: F401
from app.converters import jpeg_to_png  # noqa: F401
from app.converters import jpg_to_ico  # noqa: F401
from app.converters import jpg_to_pdf  # noqa: F401
from app.converters import jpg_to_png  # noqa: F401
from app.converters import jpg_to_txt  # noqa: F401
from app.converters import jpg_to_webp  # noqa: F401
from app.converters import m4a_to_mp3  # noqa: F401
from app.converters import md_to_html  # noqa: F401
from app.converters import md_to_pdf  # noqa: F401
from app.converters import mp3_to_flac  # noqa: F401
from app.converters import mp3_to_m4a  # noqa: F401
from app.converters import mp3_to_wav  # noqa: F401
from app.converters import pdf_to_docx  # noqa: F401
from app.converters import pdf_to_jpg  # noqa: F401
from app.converters import pdf_to_png  # noqa: F401
from app.converters import pdf_to_txt  # noqa: F401
from app.converters import png_to_ico  # noqa: F401
from app.converters import png_to_jpeg  # noqa: F401
from app.converters import png_to_jpg  # noqa: F401
from app.converters import png_to_pdf  # noqa: F401
from app.converters import png_to_svg  # noqa: F401
from app.converters import png_to_txt  # noqa: F401
from app.converters import png_to_webp  # noqa: F401
from app.converters import svg_to_png  # noqa: F401
from app.converters import tif_to_png  # noqa: F401
from app.converters import tiff_to_png  # noqa: F401
from app.converters import txt_to_docx  # noqa: F401
from app.converters import txt_to_jpeg  # noqa: F401
from app.converters import txt_to_jpg  # noqa: F401
from app.converters import txt_to_pdf  # noqa: F401
from app.converters import txt_to_png  # noqa: F401
from app.converters import wav_to_flac  # noqa: F401
from app.converters import wav_to_mp3  # noqa: F401
from app.converters import webp_to_jpg  # noqa: F401
from app.converters import webp_to_png  # noqa: F401
