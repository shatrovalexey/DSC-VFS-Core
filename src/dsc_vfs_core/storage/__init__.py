"""Подсистема хранилищ: драйверы FTP/FTPS/SFTP/IMAP/WebDAV/S3/VK/SMB и менеджер хранения."""

from dsc_vfs_core.storage.base import StorageDriver, StorageError
from dsc_vfs_core.storage.ftp import FTPDriver
from dsc_vfs_core.storage.ftps import FTPSDriver
from dsc_vfs_core.storage.imap import IMAPDriver
from dsc_vfs_core.storage.s3 import S3Driver
from dsc_vfs_core.storage.sftp import SFTPDriver
from dsc_vfs_core.storage.smb import SMBDriver
from dsc_vfs_core.storage.vk import VKDriver
from dsc_vfs_core.storage.webdav import WebDAVDriver

__all__ = [
    "FTPDriver",
    "FTPSDriver",
    "IMAPDriver",
    "S3Driver",
    "SFTPDriver",
    "SMBDriver",
    "StorageDriver",
    "StorageError",
    "VKDriver",
    "WebDAVDriver",
]