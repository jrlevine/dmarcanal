#!/usr/local/bin/python3
# parse a DMARC failure report, add it to the mysql database

import re
import email
import time
import pymysql

db = pymysql.connect(user='dmarc',passwd='x',db='dmarc', use_unicode=True)

def dmfail(h,f):
    print("===",f)
    e = email.message_from_file(h)
    if(e.get_content_type() != "multipart/report"):
        print(f,"is not a report")
        return

    for p in e.walk():
        if p.get_content_type() == "message/feedback-report":
            print("parse report")
            r = email.parser.Parser()
            fr = r.parsestr(p.get_payload()[0].as_string(), True)
            omf = fr['original-mail-from']
            origbox,origdom = (None,None)
            if omf is not None:
                fx = re.search(r'<(.+?)@(.+?)>', fr['original-mail-from'])
                if fx:
                    origbox,origdom = fx.group(1,2)
            if 'arrival-date' in fr:
                arr = int(email.utils.mktime_tz(email.utils.parsedate_tz(fr['arrival-date'])))
            else:                       # fake it with message date
                arr = int(email.utils.mktime_tz(email.utils.parsedate_tz(e['date'])))
            authres = fr['authentication-results'] if 'authentication-results' in fr else None
            
        elif(p.get_content_type() == "message/rfc822" or
            p.get_content_type() == "text/rfc822-headers"):
            try:
                m = email.message_from_string(p.get_payload(decode=True).decode())
            except:
                print("decode failed", p.get_payload(decode=True))
                raise
            #if p.is_multipart():
            #    print ("??? {} is multipart".format(p.get_content_type()))
            #    m = email.message_from_string(p.get_payload(0, decode=True).decode())
            #else:    
            frombox = fromdom = None
            mfrom = m['from']
            if mfrom:
                fx = re.search(r'<(.+)@(.+)>', mfrom)
                if(fx):
                    frombox,fromdom = fx.group(1,2)
                else:
                    t = re.sub(r'\s+|\([^)]*\)',m['from'],"") # remove blanks and comments
                    fx = re.match(r'(.+)@(.+)', t)
                    if(fx):
                        frombox,fromdom = fx.group(1,2)
            else:
                print("?? no from", m)
                return

    # OK, parsed it, now add an entry to the database
    #print fr['reported-domain'],origdom,origbox,fromdom,frombox,arr,fr['source-ip'],"==="
    #print m.as_string()
    #print "==="
    if 'source-ip' not in fr:
        print("No source IP")
        exit(1)
    ip = fr['source-ip']
    r = re.search(r'[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+|[0-9a-fA-F:]+', fr['source-ip'])
    if r:
        ip = r.group(0)
    else:
        print("bogus source IP", fr['source-ip'])
        exit(1)
        
    if ':' in ip:
        ip6 = ip
        ip4 = None
    else:
        ip4 = ip
        ip6 = None

    org = fr['reported-domain']
    if not org:
        org = fromdom

    with db.cursor() as cur:
        cur.execute("""INSERT INTO failure(serial,org,bouncedomain,bouncebox,fromdomain,
            frombox,arrival,sourceip,sourceip6,headers,authres)
            VALUES(NULL,%s,%s,%s,%s,%s,FROM_UNIXTIME(%s),INET_ATON(%s),INET6_ATON(%s),%s,%s)""",
            (org,origdom,origbox,fromdom,frombox,arr,ip4,ip6,m.as_string()[:65000],authres))
    print( "Inserted failure report",cur.lastrowid)
    db.commit()
    
if __name__ == "__main__":
    import sys
    
    if(len(sys.argv) < 2):
        dmfail(sys.stdin,"stdin");
    else:
        for f in sys.argv[1:]:
            h = open(f)
            dmfail(h, f)
            h.close()
