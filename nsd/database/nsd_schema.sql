/*M!999999\- enable the sandbox mode */ 

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
DROP TABLE IF EXISTS `auth_group`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `auth_group_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_group_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `auth_permission`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=97 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `django_admin_log`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) unsigned NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_nsd_users_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_nsd_users_id` FOREIGN KEY (`user_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `django_content_type`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `django_migrations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_migrations` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=39 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `django_session`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_approval_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_approval_history` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `action` varchar(20) NOT NULL,
  `from_status` varchar(10) NOT NULL,
  `to_status` varchar(10) NOT NULL,
  `comment` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `actor_id` bigint(20) DEFAULT NULL,
  `request_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `nsd_approval_history_actor_id_cc547c66_fk_nsd_users_id` (`actor_id`),
  KEY `nsd_approval_history_request_id_ff32095a_fk_nsd_appro` (`request_id`),
  CONSTRAINT `nsd_approval_history_actor_id_cc547c66_fk_nsd_users_id` FOREIGN KEY (`actor_id`) REFERENCES `nsd_users` (`id`),
  CONSTRAINT `nsd_approval_history_request_id_ff32095a_fk_nsd_appro` FOREIGN KEY (`request_id`) REFERENCES `nsd_approval_requests` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=83 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_approval_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_approval_requests` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `reference` varchar(20) NOT NULL,
  `request_type` varchar(15) NOT NULL,
  `action` varchar(6) NOT NULL,
  `target_id` bigint(20) unsigned DEFAULT NULL CHECK (`target_id` >= 0),
  `title` varchar(200) NOT NULL,
  `payload` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`payload`)),
  `original` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`original`)),
  `base_version` int(10) unsigned DEFAULT NULL CHECK (`base_version` >= 0),
  `status` varchar(10) NOT NULL,
  `submitted_at` datetime(6) DEFAULT NULL,
  `verified_at` datetime(6) DEFAULT NULL,
  `decided_at` datetime(6) DEFAULT NULL,
  `decision_comment` longtext NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `created_by_id` bigint(20) NOT NULL,
  `decided_by_id` bigint(20) DEFAULT NULL,
  `region_id` bigint(20) NOT NULL,
  `school_id` bigint(20) DEFAULT NULL,
  `verified_by_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `reference` (`reference`),
  KEY `nsd_approva_region__109068_idx` (`region_id`,`status`),
  KEY `nsd_approval_requests_created_by_id_7acd7da2_fk_nsd_users_id` (`created_by_id`),
  KEY `nsd_approval_requests_decided_by_id_b3168a53_fk_nsd_users_id` (`decided_by_id`),
  KEY `nsd_approval_requests_school_id_de78cc11_fk_nsd_schools_id` (`school_id`),
  KEY `nsd_approval_requests_verified_by_id_23489a88_fk_nsd_users_id` (`verified_by_id`),
  KEY `nsd_approval_requests_status_dcb734a1` (`status`),
  CONSTRAINT `nsd_approval_requests_created_by_id_7acd7da2_fk_nsd_users_id` FOREIGN KEY (`created_by_id`) REFERENCES `nsd_users` (`id`),
  CONSTRAINT `nsd_approval_requests_decided_by_id_b3168a53_fk_nsd_users_id` FOREIGN KEY (`decided_by_id`) REFERENCES `nsd_users` (`id`),
  CONSTRAINT `nsd_approval_requests_region_id_0a2f4d71_fk_nsd_regions_id` FOREIGN KEY (`region_id`) REFERENCES `nsd_regions` (`id`),
  CONSTRAINT `nsd_approval_requests_school_id_de78cc11_fk_nsd_schools_id` FOREIGN KEY (`school_id`) REFERENCES `nsd_schools` (`id`),
  CONSTRAINT `nsd_approval_requests_verified_by_id_23489a88_fk_nsd_users_id` FOREIGN KEY (`verified_by_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=29 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_audit_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_audit_logs` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `username` varchar(150) NOT NULL,
  `action` varchar(40) NOT NULL,
  `entity_type` varchar(40) NOT NULL,
  `entity_id` varchar(40) NOT NULL,
  `description` varchar(255) NOT NULL,
  `details` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`details`)),
  `ip_address` char(39) DEFAULT NULL,
  `created_at` datetime(6) NOT NULL,
  `user_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `nsd_audit_logs_user_id_69c248e3_fk_nsd_users_id` (`user_id`),
  KEY `nsd_audit_logs_action_06bf4f84` (`action`),
  KEY `nsd_audit_logs_created_at_4c4e9ce2` (`created_at`),
  CONSTRAINT `nsd_audit_logs_user_id_69c248e3_fk_nsd_users_id` FOREIGN KEY (`user_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=113 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_buildings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_buildings` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `building_type` varchar(20) NOT NULL,
  `material` varchar(12) NOT NULL,
  `classrooms` smallint(5) unsigned NOT NULL CHECK (`classrooms` >= 0),
  `floors` smallint(5) unsigned NOT NULL CHECK (`floors` >= 0),
  `year_built` smallint(5) unsigned DEFAULT NULL CHECK (`year_built` >= 0),
  `condition` varchar(10) NOT NULL,
  `maintenance_status` varchar(12) NOT NULL,
  `last_inspection_date` date DEFAULT NULL,
  `notes` varchar(255) NOT NULL,
  `school_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_building_name_per_school` (`school_id`,`name`),
  CONSTRAINT `nsd_buildings_school_id_c809b9a2_fk_nsd_schools_id` FOREIGN KEY (`school_id`) REFERENCES `nsd_schools` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1454 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_chat_messages`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_chat_messages` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `role` varchar(10) NOT NULL,
  `content` longtext NOT NULL,
  `data` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`data`)),
  `tools_used` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`tools_used`)),
  `engine` varchar(40) NOT NULL,
  `created_at` datetime(6) NOT NULL,
  `session_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `nsd_chat_messages_session_id_64256564_fk_nsd_chat_sessions_id` (`session_id`),
  CONSTRAINT `nsd_chat_messages_session_id_64256564_fk_nsd_chat_sessions_id` FOREIGN KEY (`session_id`) REFERENCES `nsd_chat_sessions` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_chat_sessions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_chat_sessions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `title` varchar(120) NOT NULL,
  `context` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`context`)),
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `user_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `nsd_chat_sessions_user_id_77b31a67_fk_nsd_users_id` (`user_id`),
  CONSTRAINT `nsd_chat_sessions_user_id_77b31a67_fk_nsd_users_id` FOREIGN KEY (`user_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_districts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_districts` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `name` varchar(80) NOT NULL,
  `region_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_district_per_region` (`region_id`,`name`),
  CONSTRAINT `nsd_districts_region_id_f8d38e4a_fk_nsd_regions_id` FOREIGN KEY (`region_id`) REFERENCES `nsd_regions` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=72 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_enrollment_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_enrollment_records` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `academic_year` varchar(9) NOT NULL,
  `male_students` int(10) unsigned NOT NULL CHECK (`male_students` >= 0),
  `female_students` int(10) unsigned NOT NULL CHECK (`female_students` >= 0),
  `students_with_disability` int(10) unsigned NOT NULL CHECK (`students_with_disability` >= 0),
  `teachers` int(10) unsigned NOT NULL CHECK (`teachers` >= 0),
  `school_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_enrollment_per_year` (`school_id`,`academic_year`),
  CONSTRAINT `nsd_enrollment_records_school_id_b7b62d3d_fk_nsd_schools_id` FOREIGN KEY (`school_id`) REFERENCES `nsd_schools` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=1337 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_facilities`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_facilities` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `facility_type` varchar(15) NOT NULL,
  `is_available` tinyint(1) NOT NULL,
  `quantity` smallint(5) unsigned NOT NULL CHECK (`quantity` >= 0),
  `condition` varchar(15) NOT NULL,
  `notes` varchar(255) NOT NULL,
  `school_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uniq_facility_type_per_school` (`school_id`,`facility_type`),
  CONSTRAINT `nsd_facilities_school_id_5147d840_fk_nsd_schools_id` FOREIGN KEY (`school_id`) REFERENCES `nsd_schools` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5149 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `code` varchar(60) NOT NULL,
  `name` varchar(120) NOT NULL,
  `description` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_regions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_regions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `code` varchar(10) NOT NULL,
  `name` varchar(80) NOT NULL,
  `name_so` varchar(80) NOT NULL,
  `capital` varchar(80) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB AUTO_INCREMENT=19 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_reports`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_reports` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `report_type` varchar(30) NOT NULL,
  `export_format` varchar(5) NOT NULL,
  `filters` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`filters`)),
  `row_count` int(10) unsigned NOT NULL CHECK (`row_count` >= 0),
  `created_at` datetime(6) NOT NULL,
  `generated_by_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `nsd_reports_generated_by_id_62943f7d_fk_nsd_users_id` (`generated_by_id`),
  CONSTRAINT `nsd_reports_generated_by_id_62943f7d_fk_nsd_users_id` FOREIGN KEY (`generated_by_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_roles` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `code` varchar(20) NOT NULL,
  `name` varchar(60) NOT NULL,
  `description` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_roles_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_roles_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `role_id` bigint(20) NOT NULL,
  `permission_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nsd_roles_permissions_role_id_permission_id_b64953e0_uniq` (`role_id`,`permission_id`),
  KEY `nsd_roles_permission_permission_id_33746aef_fk_nsd_permi` (`permission_id`),
  CONSTRAINT `nsd_roles_permission_permission_id_33746aef_fk_nsd_permi` FOREIGN KEY (`permission_id`) REFERENCES `nsd_permissions` (`id`),
  CONSTRAINT `nsd_roles_permissions_role_id_b839f6df_fk_nsd_roles_id` FOREIGN KEY (`role_id`) REFERENCES `nsd_roles` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=30 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_school_code_sequence`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_school_code_sequence` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `last_number` int(10) unsigned NOT NULL CHECK (`last_number` >= 0),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_school_contacts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_school_contacts` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `full_name` varchar(120) NOT NULL,
  `role` varchar(20) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_primary` tinyint(1) NOT NULL,
  `school_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `nsd_school_contacts_school_id_3301bf42_fk_nsd_schools_id` (`school_id`),
  CONSTRAINT `nsd_school_contacts_school_id_3301bf42_fk_nsd_schools_id` FOREIGN KEY (`school_id`) REFERENCES `nsd_schools` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=797 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_schools`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_schools` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `code` varchar(12) NOT NULL,
  `name` varchar(150) NOT NULL,
  `school_type` varchar(12) NOT NULL,
  `ownership` varchar(12) NOT NULL,
  `village` varchar(100) NOT NULL,
  `address` varchar(200) NOT NULL,
  `latitude` decimal(9,6) DEFAULT NULL,
  `longitude` decimal(9,6) DEFAULT NULL,
  `phone` varchar(30) NOT NULL,
  `email` varchar(254) NOT NULL,
  `established_year` smallint(5) unsigned DEFAULT NULL CHECK (`established_year` >= 0),
  `status` varchar(10) NOT NULL,
  `normalized_name` varchar(150) NOT NULL,
  `approved_at` datetime(6) DEFAULT NULL,
  `version` int(10) unsigned NOT NULL CHECK (`version` >= 0),
  `created_at` datetime(6) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `approved_by_id` bigint(20) DEFAULT NULL,
  `district_id` bigint(20) NOT NULL,
  `region_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `code` (`code`),
  UNIQUE KEY `uniq_school_name_per_district` (`district_id`,`normalized_name`),
  KEY `nsd_schools_region__ed0683_idx` (`region_id`,`school_type`,`ownership`),
  KEY `nsd_schools_approved_by_id_5878089b_fk_nsd_users_id` (`approved_by_id`),
  KEY `nsd_schools_normalized_name_42ff905c` (`normalized_name`),
  CONSTRAINT `nsd_schools_approved_by_id_5878089b_fk_nsd_users_id` FOREIGN KEY (`approved_by_id`) REFERENCES `nsd_users` (`id`),
  CONSTRAINT `nsd_schools_district_id_33e81a78_fk_nsd_districts_id` FOREIGN KEY (`district_id`) REFERENCES `nsd_districts` (`id`),
  CONSTRAINT `nsd_schools_region_id_fbedd7eb_fk_nsd_regions_id` FOREIGN KEY (`region_id`) REFERENCES `nsd_regions` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=605 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_users` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  `phone` varchar(30) NOT NULL,
  `preferred_language` varchar(2) NOT NULL,
  `failed_login_attempts` smallint(5) unsigned NOT NULL CHECK (`failed_login_attempts` >= 0),
  `is_locked` tinyint(1) NOT NULL,
  `locked_at` datetime(6) DEFAULT NULL,
  `must_change_password` tinyint(1) NOT NULL,
  `updated_at` datetime(6) NOT NULL,
  `region_id` bigint(20) DEFAULT NULL,
  `role_id` bigint(20) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`),
  KEY `nsd_users_region_id_4e36c186_fk_nsd_regions_id` (`region_id`),
  KEY `nsd_users_role_id_13384f32_fk_nsd_roles_id` (`role_id`),
  CONSTRAINT `nsd_users_region_id_4e36c186_fk_nsd_regions_id` FOREIGN KEY (`region_id`) REFERENCES `nsd_regions` (`id`),
  CONSTRAINT `nsd_users_role_id_13384f32_fk_nsd_roles_id` FOREIGN KEY (`role_id`) REFERENCES `nsd_roles` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=25 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_users_groups`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_users_groups` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` bigint(20) NOT NULL,
  `group_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nsd_users_groups_user_id_group_id_01f5200c_uniq` (`user_id`,`group_id`),
  KEY `nsd_users_groups_group_id_e8a2d25c_fk_auth_group_id` (`group_id`),
  CONSTRAINT `nsd_users_groups_group_id_e8a2d25c_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `nsd_users_groups_user_id_e3d770b0_fk_nsd_users_id` FOREIGN KEY (`user_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `nsd_users_user_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `nsd_users_user_permissions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `user_id` bigint(20) NOT NULL,
  `permission_id` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nsd_users_user_permissions_user_id_permission_id_e22c228d_uniq` (`user_id`,`permission_id`),
  KEY `nsd_users_user_permi_permission_id_96adb5ab_fk_auth_perm` (`permission_id`),
  CONSTRAINT `nsd_users_user_permi_permission_id_96adb5ab_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `nsd_users_user_permissions_user_id_b3579e08_fk_nsd_users_id` FOREIGN KEY (`user_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `token_blacklist_blacklistedtoken`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `token_blacklist_blacklistedtoken` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `blacklisted_at` datetime(6) NOT NULL,
  `token_id` bigint(20) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_id` (`token_id`),
  CONSTRAINT `token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk` FOREIGN KEY (`token_id`) REFERENCES `token_blacklist_outstandingtoken` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `token_blacklist_outstandingtoken`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `token_blacklist_outstandingtoken` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `token` longtext NOT NULL,
  `created_at` datetime(6) DEFAULT NULL,
  `expires_at` datetime(6) NOT NULL,
  `user_id` bigint(20) DEFAULT NULL,
  `jti` varchar(255) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_uniq` (`jti`),
  KEY `token_blacklist_outs_user_id_83bc629a_fk_nsd_users` (`user_id`),
  CONSTRAINT `token_blacklist_outs_user_id_83bc629a_fk_nsd_users` FOREIGN KEY (`user_id`) REFERENCES `nsd_users` (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

