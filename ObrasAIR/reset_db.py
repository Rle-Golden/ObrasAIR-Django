import getpass
import pymysql

clave = getpass.getpass('Contraseña de MariaDB (Enter si no tiene): ')
c = pymysql.connect(host='localhost', user='root', password=clave)
cur = c.cursor()
cur.execute('DROP DATABASE IF EXISTS obras_air')
cur.execute('CREATE DATABASE obras_air CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
c.close()
print('Base de datos obras_air creada y vacía')