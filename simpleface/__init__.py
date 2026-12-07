"""项目初始化：用 pymysql 充当 MySQLdb 驱动。

本机未安装 mysqlclient（需要 C 编译环境），pymysql 是纯 Python 实现，
通过 install_as_MySQLdb() 让 Django 的 MySQL 后端直接可用。
"""
import pymysql

pymysql.install_as_MySQLdb()