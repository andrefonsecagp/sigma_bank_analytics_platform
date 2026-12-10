#!/bin/bash 

# to allow load from local file:
mysql -u root -e "SET GLOBAL local_infile=1;"
# see list of charsets on mysql at https://planetscale.com/blog/mysql-charsets-collations
mysql -u root -e "ALTER DATABASE classicmodels CHARACTER SET latin1 COLLATE latin1_swedish_ci;"    
mysql -u root -e "USE classicmodels;"
mysql -u root < create_classicmodels.sql
mysql --local-infile=1 -u root < load_classicmodels.sql
mysql -u root -e "ALTER USER 'root'@'%' IDENTIFIED BY 'rootpassword';\
    ALTER USER 'root'@'localhost' IDENTIFIED BY 'rootpassword';\
    FLUSH PRIVILEGES;"