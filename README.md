# dmarcanal
DMARC analysis scripts

These two Python scripts read DMARC aggregate and failure reports
and put some of the interesting bits into a MySQL database.

At the moment there are no analysis tools for the database, but you
can find out a lot with a few SQL queries.

## dmarc.sql

Creates the tables in the MySQL database.  You have to create a dmarc
MySQL user to own them. Be sure to update the password in the scripts if you use something better than "x".

## dmarcagg.py

Reads an aggregate report from the standard input, or from
files listed on the command line, and puts
info into tables `report`, `rptrecord`, `rptrecdkim`, and `rptrecspf`.

I've used this to analyze over 800,000 DMARC reports and I think it
handles most of the variants found in the wild.

## dmarcfail.py

Reads a failure report from the standard input, or from
files listed on the command line, and puts
info into table `failure`.

A lot of failure reports look nothing like what the DMARC standards says
xthey should.  In that case it gives up and makes no attempt to guess
what might have been intended.
