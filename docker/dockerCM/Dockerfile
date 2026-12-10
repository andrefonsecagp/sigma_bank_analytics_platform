FROM mysql:8.0

WORKDIR /cm

COPY * .

# See initializing a fresh instance at https://hub.docker.com/_/mysql
RUN mv ./setup_classicmodels.sh /docker-entrypoint-initdb.d

ENV MYSQL_ALLOW_EMPTY_PASSWORD="yes"
EXPOSE 3306

# Set the default user for the MySQL image
USER mysql

# Set environment variables for the new user
ENV MYSQL_USER=student
ENV MYSQL_PASSWORD=password
ENV MYSQL_DATABASE=classicmodels