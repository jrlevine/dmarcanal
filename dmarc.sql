-- MySQL dump 10.13  Distrib 8.4.8, for FreeBSD14.3 (amd64)
--
-- Host: localhost    Database: dmarc
-- ------------------------------------------------------
-- Server version	8.4.8

--
-- Table structure for table `failure`
--

DROP TABLE IF EXISTS `failure`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `failure` (
  `serial` int unsigned NOT NULL AUTO_INCREMENT,
  `org` varchar(255) NOT NULL,
  `bouncedomain` varchar(255) DEFAULT NULL,
  `bouncebox` varchar(255) DEFAULT NULL,
  `fromdomain` varchar(255) DEFAULT NULL,
  `frombox` varchar(255) DEFAULT NULL,
  `arrival` timestamp NULL DEFAULT NULL,
  `sourceip` int unsigned DEFAULT NULL,
  `sourceip6` binary(16) DEFAULT NULL,
  `headers` text,
  `authres` text,
  PRIMARY KEY (`serial`),
  KEY `sourceip` (`sourceip`),
  KEY `fromdomain` (`fromdomain`),
  KEY `bouncedomain` (`bouncedomain`)
) ENGINE=InnoDB AUTO_INCREMENT=5058 DEFAULT CHARSET=utf8mb3;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `report`
--

DROP TABLE IF EXISTS `report`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `report` (
  `serial` int unsigned NOT NULL AUTO_INCREMENT,
  `mindate` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `maxdate` timestamp NOT NULL,
  `domain` varchar(255) CHARACTER SET ascii COLLATE ascii_general_ci DEFAULT NULL,
  `org` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `reportid` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `email` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `extra_contact_info` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `policy_adkim` varchar(20) CHARACTER SET ascii COLLATE ascii_general_ci DEFAULT NULL,
  `policy_aspf` varchar(20) CHARACTER SET ascii COLLATE ascii_general_ci DEFAULT NULL,
  `policy_p` varchar(20) CHARACTER SET ascii COLLATE ascii_general_ci DEFAULT NULL,
  `policy_sp` varchar(20) CHARACTER SET ascii COLLATE ascii_general_ci DEFAULT NULL,
  `policy_pct` tinyint unsigned DEFAULT NULL,
  PRIMARY KEY (`serial`),
  UNIQUE KEY `domain` (`org`,`domain`,`reportid`),
  KEY `dom` (`domain`)
) ENGINE=InnoDB AUTO_INCREMENT=666168 DEFAULT CHARSET=ascii;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `rptrecdkim`
--

DROP TABLE IF EXISTS `rptrecdkim`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `rptrecdkim` (
  `recserial` int unsigned NOT NULL,
  `dkimdomain` varchar(255) DEFAULT NULL,
  `dkimselector` varchar(255) DEFAULT NULL,
  `dkimresult` enum('none','neutral','pass','fail','temperror','permerror') DEFAULT NULL,
  KEY `recserial` (`recserial`),
  CONSTRAINT `rptrecdkim_ibfk_1` FOREIGN KEY (`recserial`) REFERENCES `rptrecord` (`recserial`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `rptrecord`
--

DROP TABLE IF EXISTS `rptrecord`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `rptrecord` (
  `serial` int unsigned NOT NULL,
  `recserial` int unsigned NOT NULL AUTO_INCREMENT,
  `ip` int unsigned DEFAULT NULL,
  `ip6` binary(16) DEFAULT NULL,
  `rcount` int unsigned NOT NULL,
  `disposition` enum('none','quarantine','reject') CHARACTER SET ascii COLLATE ascii_general_ci DEFAULT NULL,
  `reason` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `spf_align` enum('fail','pass') CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `dkim_align` enum('fail','pass') CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  `identifier_hfrom` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
  PRIMARY KEY (`recserial`),
  KEY `serial` (`serial`,`ip`),
  KEY `serial6` (`serial`,`ip6`),
  CONSTRAINT `rptrecord_ibfk_1` FOREIGN KEY (`serial`) REFERENCES `report` (`serial`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10828919 DEFAULT CHARSET=ascii;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `rptrecspf`
--

DROP TABLE IF EXISTS `rptrecspf`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `rptrecspf` (
  `recserial` int unsigned NOT NULL,
  `spfdomain` varchar(255) DEFAULT NULL,
  `spfresult` enum('none','neutral','pass','fail','softfail','temperror','permerror') DEFAULT NULL,
  KEY `recserial` (`recserial`),
  CONSTRAINT `rptrecspf_ibfk_1` FOREIGN KEY (`recserial`) REFERENCES `rptrecord` (`recserial`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
