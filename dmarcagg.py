#!/usr/bin/env python3
# parse a DMARC aggregate report, add it to the mysql database

import re
import email
import time
import pymysql
import gzip
import zipfile
import io
import xml.etree.ElementTree as ET
from email.header import Header, decode_header, make_header
from time import sleep

db = pymysql.connect(user='dmarc',password='x',database='dmarc', use_unicode=True)

ntry = 5                                # number of sql retries
debug = False

def dmagg(h,f):
    try:
        e = email.message_from_file(h)
    except Exception as err:
        print("cannot read mail message", h)
        return
    etype = e.get_content_type().lower()
    esubj = e['subject']
    esh = str(make_header(decode_header(esubj)))
    print(time.ctime(), "subject", esh)
    r = re.search(r'Report-ID:\s*<?([-0-9a-z.]+)>?', esh)
    if r:
        reportid = r.group(1)
    else:
        reportid = None
    print(etype)

    # find the attachment.
    # v will be type gzip or zip
    # ex is the part with the file
    v = None
    ex = None
    for ep in e.walk():
        if ep.is_multipart():
            continue
        if ep.get_content_maintype() == 'application':
            et = ep.get_content_subtype()
            if et == 'gzip':
                v = 'g'
                ex = ep
                break
            elif et in ('zip', 'x-zip-compressed'):
                v = 'z'
                ex = ep
                break
            else:
                # guess from the filename
                fn = ep.get_filename()
                #print("filename", fn)
                if not fn:
                    print("mystery attachment")
                    continue
                if fn.endswith(".gz"):
                    v = 'g'
                    ex = ep
                    break
                elif fn.endswith(".zip"):
                    v = 'z'
                    ex = ep
                    break
                else:
                    print("mystery filename", fn)

    if not ex:
        print("??? no attachment found")
        return

    # extract and decode the file
    c = ex.get_payload(decode=True)
    if v == 'g':
        try:
            xml = gzip.decompress(c)
        except Exception as err:
            print("??? gunzip failed", err)
            return
    elif v == 'z':
        try:
            with io.BytesIO(c) as zfile:
                z = zipfile.ZipFile(zfile, mode='r')
                zn = z.infolist()   # extract the first one
                with z.open(zn[0]) as f:
                    xml = f.read()
        except Exception as err:
            print("??? unzip failed", err)
            return
    else:
        print("??? mystery type", v)
        return
            
    # process the XML
    try:
        xp = ET.fromstring(xml)
    except Exception as err:
        print("??? bad XML", err)
        return

    # for german pedants
    ns = { 'a': "urn:ietf:params:xml:ns:dmarc-2.0" }
    def elf(e, a, noneok=False):
        """
        element find
        find attribute a in e
        """
        m = e.find(a)
        if m is not None:
            return m
        m = e.find(f"a:{a}", ns)
        if m is not None or noneok:
            return m
        raise Exception(f"No attribute {a} in {e}")

    def elfall(e, a, noneok=False):
        """
        element find
        find attribute a in e
        """
        m = e.findall(a)
        #if debug:
        #    print("findall", a, m)
        if m is not None and len(m) > 0:
            return m
        m = e.findall(f"a:{a}", ns)
        #if debug:
        #    print("findall2", a, m)
        if m is not None or noneok:
            return m
        raise Exception(f"No attribute {a} in {e}")

    metadata = elf(xp, 'report_metadata')
    daterange = elf(metadata, 'date_range')
    b = elf(daterange, 'begin')
    efrom = b.text.strip()
    if not efrom.isdecimal() or efrom == "0":
        print("bogus from date", efrom)
        efrom = "1328176549"            # a long time ago
    b = elf(daterange, 'end')
    eto = b.text.strip()
    if not eto.isdecimal() or eto == "0":
        print("??? bogus to date", eto)
        return
    b = elf(metadata, 'org_name')
    eorg = b.text
    if eorg is None:
        eorg = ''
    
    b = elf(metadata, 'report_id')
    eid = b.text
    if eid is None:
        eid = ''
    eemail = elf(metadata, 'email', noneok=True)
    if eemail is not None:
        eemail = eemail.text
    else:
        eemail = ''
    extra = elf(metadata, 'extra_contact_info', noneok=True)
    if extra is not None:
        extra = extra.text
    else:
        extra = ''
    #print(efrom, eto, eorg, eid, eemail, extra)

    polpub = elf(xp, 'policy_published')
    b = elf(polpub, 'domain')
    domain = b.text
    if domain == '' or domain is None:
        print("??? Empty domain")
        return
    policy_adkim = elf(polpub, 'adkim', noneok=True)
    if policy_adkim is not None:
        policy_adkim = policy_adkim.text
    policy_aspf = elf(polpub, 'aspf', noneok=True)
    if policy_aspf is not None:
        policy_aspf = policy_aspf.text
    b = elf(polpub, 'p')
    policy_p = b.text
    policy_sp = elf(polpub, 'sp', noneok=True)
    if policy_sp is not None:
        policy_sp = policy_sp.text
    policy_pct = elf(polpub, 'pct', noneok=True)
    if policy_pct is not None:
        policy_pct = policy_pct.text
    if policy_pct is not None and not policy_pct.isdecimal():
        policy_pct = None
        
    # print(domain, policy_adkim, policy_aspf, policy_p, policy_sp,policy_pct)

    for t in range(ntry):             # sql retry
        try:
            with db.cursor() as cur:
                # is it already there
                cur.execute("""SELECT org,reportid,domain,serial FROM report WHERE reportid=%s AND org=%s AND domain=%s""", (eid,eorg,domain));
                r = cur.fetchone()
                if r:
                    (xorg, xreportid, xdomain,xserial) = r
                    print(f"??? Already have {xorg} {xdomain} {xreportid} {xserial}")
                    return

                sql = """INSERT INTO report(mindate,maxdate,domain,org,reportid,email,extra_contact_info,policy_adkim,policy_aspf,policy_p,
                    policy_sp,policy_pct) VALUES(FROM_UNIXTIME(%s),FROM_UNIXTIME(%s),%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
                cur.execute(sql, (efrom, eto, domain, eorg, eid, eemail, extra, policy_adkim, policy_aspf, policy_p, policy_sp, policy_pct))
                rptserial = cur.lastrowid
                print("rowid", rptserial)
        
                for rec in elfall(xp, 'record'):
                    row = elf(rec, 'row')

                    ip = elf(row, 'source_ip').text
                    if not ip:
                        print("no ip", ip)
                        continue
                    count = elf(row, 'count').text

                    polval = elf(row, 'policy_evaluated')
                    disp = elf(polval, 'disposition').text
                    if disp not in ('none','quarantine','reject'):
                        print("bogus disp", disp)
                        disp = None

                    dkim_align = elf(polval, 'dkim', noneok=True)
                    if dkim_align is not None:
                        dkim_align = dkim_align.text
                        if dkim_align not in ('fail','pass'):
                            print("bogus dkim align", dkim_align)
                            dkim_align = None

                    spf_align = elf(polval, 'spf', noneok=True)
                    if spf_align is not None:
                        spf_align = spf_align.text
                        if spf_align not in ('fail','pass'):
                            print("bogus spf align", spf_align)
                            spf_align = None

                    reason = None
                    preason = elf(polval, 'reason', noneok=True)
                    if preason is not None:
                        reason = elf(preason, 'type', noneok=True)
                        if reason is not None:
                            if reason.text is not None:
                                reason = reason.text
                            else:
                                reason = ''
                            prc = elf(preason, 'comment', noneok=True)
                            if prc is not None and prc.text is not None:
                                reason += '/' + prc.text
                            reason = reason[:254]   # not too long

                    ids = elf(rec, 'identifiers', noneok=True)
                    if ids is None:
                        ids = elf(rec, 'identities', noneok=True)
                    if ids is not None:
                        hf = elf(ids, 'header_from', noneok=True)
                        if hf is not None:
                            identifier_hfrom = hf.text
                        else:
                            if debug:
                                print("Missing header_from")
                            identifier_hfrom = None
                    else:
                        print("no header_from")
                        identifier_hfrom = None

                    if ':' in ip:
                        ip6 = ip
                        ip4 = None
                    else:
                        ip4 = ip
                        ip6 = None
                        if not re.match(r'^\d+\.\d+\.\d+\.\d+$', ip):
                            print("bogus IP", ip)
                            continue
                    cur.execute("""INSERT INTO rptrecord(serial,ip,ip6,rcount,disposition,reason,spf_align,dkim_align,identifier_hfrom)
                        VALUES(%s, inet_aton(%s), inet6_aton(%s), %s, %s, %s, %s, %s, %s)""",
                        (rptserial, ip4, ip6, count, disp, reason, spf_align, dkim_align, identifier_hfrom))
                    recserial = cur.lastrowid

                    # list of DKIM and SPF results
                    authres = elf(rec, 'auth_results', noneok=True)
                    if authres is None or authres == '':
                        print("no auth results")
                        continue
                    arlist = elfall(authres, 'dkim', noneok=True)
                    if arlist is None:
                        continue    # wow, that's broken
                    for dkim in arlist:
                        dkdomain = elf(dkim, 'domain', noneok=True)
                        if dkdomain is None:
                            continue
                        dkdomain = dkdomain.text
                        if dkdomain == '':
                            continue
                        dkresult = elf(dkim, 'result').text
                        if dkresult not in ('none','neutral','pass','fail','temperror','permerror'):
                            print("bogus dkim result", dkresult)
                            dkresult = None
                        dksel = elf(dkim, 'selector', noneok=True)
                        if dksel is not None:
                            dksel = dksel.text
                        cur.execute("""INSERT INTO rptrecdkim(recserial, dkimdomain, dkimselector, dkimresult) VALUES(%s,%s,%s, %s)""",
                            (recserial, dkdomain, dksel, dkresult))

                    arlist = elfall(authres, 'spf', noneok=True)
                    if not arlist:
                        continue    # wow, that's broken
                    for spf in arlist:
                        spfdomain = elf(spf, 'domain', noneok=True)
                        if spfdomain is None:
                            continue
                        spfdomain = spfdomain.text
                        if spfdomain == '':
                            continue
                        spfresult = elf(spf, 'result').text
                        if spfresult == 'hardfail':
                            spfresult = 'fail'  # clueless italians
                        if spfresult not in ('none','neutral','pass','fail','softfail','temperror','permerror'):
                            print("bogus spf result", spfresult)
                            spfresult = None

                        cur.execute("""INSERT INTO rptrecspf(recserial, spfdomain, spfresult) VALUES(%s,%s,%s)""",
                            (recserial, spfdomain, spfresult))
            # end cursor
            db.commit()
            break   # it worked
        except (pymysql.err.OperationalError, pymysql.err.InterfaceError) as err:
            if err.args[0] in (0,1213,1205,2013):
                print(f"update deadlock {t}, try again", err, flush=True)
                sleep(5)
                db.ping(reconnect=True)  # in case of timeouts
                continue
            raise                           # something else went wrong
        # end ntry
    # end of dmagg
                
if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(
                    prog='DMARC Aggregate',
                    description='Parse aggregate reports')
    parser.add_argument("-d", action='store_true', help='Debug')
    parser.add_argument("-f", action='store_true', help='Read filenames from stdin')
    parser.add_argument('files', nargs='*')
    args = parser.parse_args()
    
    debug = args.d
    if debug:
        print("debugging")
    if args.f:
        for fn in sys.stdin:
            f = fn.strip()
            print("===", f)
            with  open(f) as h:
                dmagg(h, f)
            
    elif args.files:
        for f in args.files:
            print("===", f)
            with  open(f) as h:
                dmagg(h, f)
    else:
        dmagg(sys.stdin,"stdin");
