-- FarmBridge AI — Neon Serverless PostgreSQL Schema
-- Generated from SQLAlchemy ORM models (backend/app/models/models.py).
-- Note: Runtime startup and backend/app/db/migrate_sqlite_to_neon.py apply these idempotently.

CREATE TABLE IF NOT EXISTS agricultural_sources (
	id SERIAL NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	publishing_org VARCHAR(150) NOT NULL, 
	url VARCHAR(500), 
	publication_date VARCHAR(50), 
	last_verified_date VARCHAR(50), 
	region VARCHAR(100), 
	crop VARCHAR(100), 
	topic VARCHAR(100) NOT NULL, 
	language VARCHAR(10), 
	version VARCHAR(50), 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_agricultural_sources_id ON agricultural_sources (id);

CREATE TABLE IF NOT EXISTS crop_variety_info (
	id SERIAL NOT NULL, 
	crop_name VARCHAR(150) NOT NULL, 
	crop_name_kn VARCHAR(150), 
	variety_name VARCHAR(150) NOT NULL, 
	state VARCHAR(200), 
	district VARCHAR(255), 
	agroclimatic_zone VARCHAR(255), 
	season VARCHAR(120), 
	irrigation_type VARCHAR(120), 
	duration_days_min INTEGER, 
	duration_days_max INTEGER, 
	duration_text VARCHAR(120), 
	yield_potential_quintal_acre FLOAT, 
	yield_potential_text VARCHAR(255), 
	soil_climate_requirements TEXT, 
	resistance_tolerance TEXT, 
	release_year INTEGER, 
	notification_year INTEGER, 
	recommended_region VARCHAR(255), 
	publishing_org VARCHAR(255), 
	official_source_title VARCHAR(255), 
	official_source_url VARCHAR(500), 
	publication_year VARCHAR(30), 
	page_or_bulletin VARCHAR(150), 
	evidence_category VARCHAR(80), 
	notes TEXT, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_crop_variety_info_crop_name ON crop_variety_info (crop_name);
CREATE INDEX IF NOT EXISTS ix_crop_variety_info_id ON crop_variety_info (id);
CREATE INDEX IF NOT EXISTS ix_crop_variety_info_variety_name ON crop_variety_info (variety_name);

CREATE TABLE IF NOT EXISTS crops (
	id SERIAL NOT NULL, 
	name_en VARCHAR(100) NOT NULL, 
	name_kn VARCHAR(100) NOT NULL, 
	name_hi VARCHAR(100) NOT NULL, 
	category VARCHAR(50), 
	ideal_soil_types JSON, 
	min_ph FLOAT, 
	max_ph FLOAT, 
	water_requirement_level VARCHAR(50), 
	irrigation_needed BOOLEAN, 
	duration_days_min INTEGER, 
	duration_days_max INTEGER, 
	suitable_seasons JSON, 
	suitable_districts JSON, 
	cost_per_acre_min FLOAT, 
	cost_per_acre_max FLOAT, 
	yield_per_acre_min FLOAT, 
	yield_per_acre_max FLOAT, 
	yield_unit VARCHAR(30), 
	avg_market_price FLOAT, 
	is_high_value_alternative BOOLEAN, 
	major_risks_en TEXT, 
	major_risks_kn TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_crops_id ON crops (id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_crops_name_en ON crops (name_en);

CREATE TABLE IF NOT EXISTS dataset_import_meta (
	id SERIAL NOT NULL, 
	dataset_identifier VARCHAR(100) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	publishing_org VARCHAR(255) NOT NULL, 
	source_url VARCHAR(500), 
	category VARCHAR(100) NOT NULL, 
	total_records INTEGER, 
	coverage_summary TEXT, 
	reporting_period VARCHAR(100), 
	license_info VARCHAR(150), 
	import_status VARCHAR(50), 
	imported_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_dataset_import_meta_dataset_identifier ON dataset_import_meta (dataset_identifier);
CREATE INDEX IF NOT EXISTS ix_dataset_import_meta_id ON dataset_import_meta (id);

CREATE TABLE IF NOT EXISTS district_boundary_mappings (
	id SERIAL NOT NULL, 
	state_name VARCHAR(100) NOT NULL, 
	canonical_district_name VARCHAR(100) NOT NULL, 
	aliases JSON, 
	historical_bifurcations TEXT, 
	agroclimatic_zone VARCHAR(150), 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_district_boundary_mappings_canonical_district_name ON district_boundary_mappings (canonical_district_name);
CREATE INDEX IF NOT EXISTS ix_district_boundary_mappings_id ON district_boundary_mappings (id);

CREATE TABLE IF NOT EXISTS district_crop_statistics (
	id SERIAL NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	crop_name VARCHAR(150) NOT NULL, 
	crop_name_kn VARCHAR(150), 
	crop_name_hi VARCHAR(150), 
	crop_category VARCHAR(100), 
	season VARCHAR(80), 
	reporting_year VARCHAR(30), 
	cultivated_area_ha FLOAT, 
	production_tonnes FLOAT, 
	yield_kg_per_ha FLOAT, 
	rank_in_district INTEGER, 
	is_major_crop BOOLEAN, 
	data_type VARCHAR(50), 
	source_title VARCHAR(255), 
	source_url VARCHAR(500), 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_district_crop_statistics_crop_name ON district_crop_statistics (crop_name);
CREATE INDEX IF NOT EXISTS ix_district_crop_statistics_district ON district_crop_statistics (district);
CREATE INDEX IF NOT EXISTS ix_district_crop_statistics_id ON district_crop_statistics (id);
CREATE INDEX IF NOT EXISTS ix_district_crop_statistics_state ON district_crop_statistics (state);

CREATE TABLE IF NOT EXISTS district_soil_profiles (
	id SERIAL NOT NULL, 
	state VARCHAR(100) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	taluk_block VARCHAR(300), 
	village VARCHAR(150), 
	soil_classification VARCHAR(255), 
	major_soil_group VARCHAR(255), 
	soil_texture VARCHAR(255), 
	soil_depth VARCHAR(150), 
	soil_ph_min FLOAT, 
	soil_ph_max FLOAT, 
	soil_ph_category VARCHAR(150), 
	organic_carbon_pct FLOAT, 
	organic_carbon_category VARCHAR(150), 
	electrical_conductivity_ds_m FLOAT, 
	salinity_category VARCHAR(150), 
	available_nitrogen_kg_ha FLOAT, 
	nitrogen_status VARCHAR(150), 
	available_phosphorus_kg_ha FLOAT, 
	phosphorus_status VARCHAR(150), 
	available_potassium_kg_ha FLOAT, 
	potassium_status VARCHAR(150), 
	secondary_micronutrients JSON, 
	drainage_class VARCHAR(200), 
	water_holding_capacity VARCHAR(150), 
	erosion_status VARCHAR(200), 
	land_capability_class VARCHAR(150), 
	land_suitability TEXT, 
	scale_or_resolution VARCHAR(200), 
	observation_period VARCHAR(100), 
	measurement_type VARCHAR(100), 
	source_title VARCHAR(255), 
	source_url VARCHAR(500), 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_district_soil_profiles_district ON district_soil_profiles (district);
CREATE INDEX IF NOT EXISTS ix_district_soil_profiles_id ON district_soil_profiles (id);
CREATE INDEX IF NOT EXISTS ix_district_soil_profiles_state ON district_soil_profiles (state);

CREATE TABLE IF NOT EXISTS government_schemes (
	id SERIAL NOT NULL, 
	scheme_code VARCHAR(50) NOT NULL, 
	official_name_en VARCHAR(255) NOT NULL, 
	official_name_kn VARCHAR(255) NOT NULL, 
	official_name_hi VARCHAR(255) NOT NULL, 
	administering_authority VARCHAR(150) NOT NULL, 
	description_en TEXT NOT NULL, 
	description_kn TEXT NOT NULL, 
	description_hi TEXT, 
	benefits_summary TEXT NOT NULL, 
	applicable_region VARCHAR(100), 
	required_documents JSON, 
	application_procedure TEXT, 
	official_url VARCHAR(500), 
	last_verified_date VARCHAR(50), 
	is_active BOOLEAN, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_government_schemes_id ON government_schemes (id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_government_schemes_scheme_code ON government_schemes (scheme_code);

CREATE TABLE IF NOT EXISTS knowledge_document_sources (
	id SERIAL NOT NULL, 
	file_hash VARCHAR(64) NOT NULL, 
	original_filename VARCHAR(255) NOT NULL, 
	stored_filepath VARCHAR(500) NOT NULL, 
	file_type VARCHAR(20) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	publishing_org VARCHAR(200), 
	source_url VARCHAR(500), 
	publication_date VARCHAR(50), 
	last_verified_date VARCHAR(50), 
	verification_status VARCHAR(50), 
	region VARCHAR(100), 
	crop VARCHAR(100), 
	topic VARCHAR(150), 
	language VARCHAR(10), 
	license_info VARCHAR(150), 
	status VARCHAR(50), 
	total_chunks INTEGER, 
	error_message TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_knowledge_document_sources_file_hash ON knowledge_document_sources (file_hash);
CREATE INDEX IF NOT EXISTS ix_knowledge_document_sources_id ON knowledge_document_sources (id);

CREATE TABLE IF NOT EXISTS market_observations (
	id SERIAL NOT NULL, 
	commodity_name VARCHAR(100) NOT NULL, 
	commodity_name_kn VARCHAR(100), 
	variety VARCHAR(100), 
	market_center VARCHAR(150) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	state VARCHAR(100), 
	min_price FLOAT NOT NULL, 
	max_price FLOAT NOT NULL, 
	modal_price FLOAT NOT NULL, 
	price_unit VARCHAR(30), 
	observation_date VARCHAR(50) NOT NULL, 
	source VARCHAR(100), 
	retrieved_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_market_observations_commodity_name ON market_observations (commodity_name);
CREATE INDEX IF NOT EXISTS ix_market_observations_district ON market_observations (district);
CREATE INDEX IF NOT EXISTS ix_market_observations_id ON market_observations (id);
CREATE INDEX IF NOT EXISTS ix_market_observations_market_center ON market_observations (market_center);

CREATE TABLE IF NOT EXISTS nearby_services (
	id SERIAL NOT NULL, 
	service_type VARCHAR(100) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	district VARCHAR(100) NOT NULL, 
	state VARCHAR(100), 
	address VARCHAR(300) NOT NULL, 
	pin_code VARCHAR(20), 
	phone VARCHAR(50), 
	latitude FLOAT, 
	longitude FLOAT, 
	verified BOOLEAN, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_nearby_services_district ON nearby_services (district);
CREATE INDEX IF NOT EXISTS ix_nearby_services_id ON nearby_services (id);

CREATE TABLE IF NOT EXISTS users (
	id SERIAL NOT NULL, 
	phone_or_email VARCHAR(100) NOT NULL, 
	hashed_password VARCHAR(255) NOT NULL, 
	full_name VARCHAR(150), 
	preferred_language VARCHAR(10), 
	is_active BOOLEAN, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	updated_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id)
);
CREATE INDEX IF NOT EXISTS ix_users_id ON users (id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_phone_or_email ON users (phone_or_email);

CREATE TABLE IF NOT EXISTS conversations (
	id VARCHAR(64) NOT NULL, 
	user_id INTEGER, 
	title VARCHAR(200), 
	language VARCHAR(10), 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	updated_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX IF NOT EXISTS ix_conversations_id ON conversations (id);
CREATE INDEX IF NOT EXISTS ix_conversations_user_id ON conversations (user_id);

CREATE TABLE IF NOT EXISTS crop_guides (
	id SERIAL NOT NULL, 
	crop_id INTEGER NOT NULL, 
	stage_name VARCHAR(100) NOT NULL, 
	stage_order INTEGER, 
	days_from_sowing_start INTEGER, 
	days_from_sowing_end INTEGER, 
	instructions_en TEXT NOT NULL, 
	instructions_kn TEXT NOT NULL, 
	instructions_hi TEXT NOT NULL, 
	inputs_needed VARCHAR(255), 
	warnings VARCHAR(255), 
	source_authority VARCHAR(150), 
	PRIMARY KEY (id), 
	FOREIGN KEY(crop_id) REFERENCES crops (id)
);
CREATE INDEX IF NOT EXISTS ix_crop_guides_crop_id ON crop_guides (crop_id);
CREATE INDEX IF NOT EXISTS ix_crop_guides_id ON crop_guides (id);

CREATE TABLE IF NOT EXISTS crop_plans (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	crop_id INTEGER NOT NULL, 
	crop_name VARCHAR(100) NOT NULL, 
	planting_date TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	total_area FLOAT, 
	area_unit VARCHAR(20), 
	status VARCHAR(50), 
	notes TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(crop_id) REFERENCES crops (id)
);
CREATE INDEX IF NOT EXISTS ix_crop_plans_id ON crop_plans (id);
CREATE INDEX IF NOT EXISTS ix_crop_plans_user_id ON crop_plans (user_id);

CREATE TABLE IF NOT EXISTS farmer_profiles (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	farm_name VARCHAR(150), 
	state VARCHAR(100), 
	district VARCHAR(100), 
	taluk VARCHAR(100), 
	village VARCHAR(100), 
	latitude FLOAT, 
	longitude FLOAT, 
	farm_size FLOAT, 
	farm_size_unit VARCHAR(20), 
	soil_type VARCHAR(100), 
	soil_ph FLOAT, 
	nitrogen_level VARCHAR(50), 
	phosphorus_level VARCHAR(50), 
	potassium_level VARCHAR(50), 
	organic_carbon FLOAT, 
	irrigation_available BOOLEAN, 
	irrigation_type VARCHAR(100), 
	water_source VARCHAR(100), 
	current_crops JSON, 
	previous_crops JSON, 
	farming_season VARCHAR(50), 
	farming_type VARCHAR(50), 
	budget_range VARCHAR(50), 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	updated_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX IF NOT EXISTS ix_farmer_profiles_id ON farmer_profiles (id);
CREATE INDEX IF NOT EXISTS ix_farmer_profiles_user_id ON farmer_profiles (user_id);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
	id SERIAL NOT NULL, 
	source_id INTEGER NOT NULL, 
	chunk_index INTEGER, 
	page_number INTEGER, 
	heading VARCHAR(255), 
	content TEXT NOT NULL, 
	language VARCHAR(10), 
	embedding JSON, 
	metadata_json JSON, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(source_id) REFERENCES knowledge_document_sources (id)
);
CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_id ON knowledge_chunks (id);
CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_source_id ON knowledge_chunks (source_id);

CREATE TABLE IF NOT EXISTS knowledge_documents (
	id SERIAL NOT NULL, 
	source_id INTEGER NOT NULL, 
	topic VARCHAR(100) NOT NULL, 
	title VARCHAR(255) NOT NULL, 
	content_en TEXT NOT NULL, 
	content_kn TEXT NOT NULL, 
	content_hi TEXT, 
	keywords JSON, 
	PRIMARY KEY (id), 
	FOREIGN KEY(source_id) REFERENCES agricultural_sources (id)
);
CREATE INDEX IF NOT EXISTS ix_knowledge_documents_id ON knowledge_documents (id);
CREATE INDEX IF NOT EXISTS ix_knowledge_documents_source_id ON knowledge_documents (source_id);

CREATE TABLE IF NOT EXISTS scheme_eligibility_assessments (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	scheme_id INTEGER NOT NULL, 
	overall_status VARCHAR(50) NOT NULL, 
	evaluation_details JSON, 
	missing_fields JSON, 
	evaluated_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(scheme_id) REFERENCES government_schemes (id)
);
CREATE INDEX IF NOT EXISTS ix_scheme_eligibility_assessments_id ON scheme_eligibility_assessments (id);
CREATE INDEX IF NOT EXISTS ix_scheme_eligibility_assessments_scheme_id ON scheme_eligibility_assessments (scheme_id);
CREATE INDEX IF NOT EXISTS ix_scheme_eligibility_assessments_user_id ON scheme_eligibility_assessments (user_id);

CREATE TABLE IF NOT EXISTS scheme_eligibility_rules (
	id SERIAL NOT NULL, 
	scheme_id INTEGER NOT NULL, 
	rule_code VARCHAR(50) NOT NULL, 
	field_name VARCHAR(100) NOT NULL, 
	operator VARCHAR(20) NOT NULL, 
	expected_value VARCHAR(100) NOT NULL, 
	condition_description_en VARCHAR(255) NOT NULL, 
	condition_description_kn VARCHAR(255) NOT NULL, 
	is_mandatory BOOLEAN, 
	PRIMARY KEY (id), 
	FOREIGN KEY(scheme_id) REFERENCES government_schemes (id)
);
CREATE INDEX IF NOT EXISTS ix_scheme_eligibility_rules_id ON scheme_eligibility_rules (id);
CREATE INDEX IF NOT EXISTS ix_scheme_eligibility_rules_scheme_id ON scheme_eligibility_rules (scheme_id);

CREATE TABLE IF NOT EXISTS uploaded_documents (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	file_name VARCHAR(255) NOT NULL, 
	file_type VARCHAR(50) NOT NULL, 
	file_path VARCHAR(500) NOT NULL, 
	document_category VARCHAR(50), 
	ocr_status VARCHAR(50), 
	extracted_text TEXT, 
	structured_data JSON, 
	plain_explanation TEXT, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE INDEX IF NOT EXISTS ix_uploaded_documents_id ON uploaded_documents (id);
CREATE INDEX IF NOT EXISTS ix_uploaded_documents_user_id ON uploaded_documents (user_id);

CREATE TABLE IF NOT EXISTS conversation_messages (
	id SERIAL NOT NULL, 
	conversation_id VARCHAR(64) NOT NULL, 
	sender VARCHAR(20) NOT NULL, 
	content TEXT NOT NULL, 
	language VARCHAR(10), 
	citations JSON, 
	follow_up_questions JSON, 
	warnings JSON, 
	provider VARCHAR(50), 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(conversation_id) REFERENCES conversations (id)
);
CREATE INDEX IF NOT EXISTS ix_conversation_messages_conversation_id ON conversation_messages (conversation_id);
CREATE INDEX IF NOT EXISTS ix_conversation_messages_id ON conversation_messages (id);

CREATE TABLE IF NOT EXISTS crop_tasks (
	id SERIAL NOT NULL, 
	crop_plan_id INTEGER NOT NULL, 
	task_title_en VARCHAR(200) NOT NULL, 
	task_title_kn VARCHAR(200) NOT NULL, 
	task_description TEXT, 
	due_date TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	priority VARCHAR(20), 
	status VARCHAR(30), 
	rationale VARCHAR(255), 
	completed_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(crop_plan_id) REFERENCES crop_plans (id)
);
CREATE INDEX IF NOT EXISTS ix_crop_tasks_crop_plan_id ON crop_tasks (crop_plan_id);
CREATE INDEX IF NOT EXISTS ix_crop_tasks_id ON crop_tasks (id);

CREATE TABLE IF NOT EXISTS farm_expenses (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	crop_plan_id INTEGER, 
	category VARCHAR(50) NOT NULL, 
	amount FLOAT NOT NULL, 
	description VARCHAR(255), 
	expense_date TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(crop_plan_id) REFERENCES crop_plans (id)
);
CREATE INDEX IF NOT EXISTS ix_farm_expenses_id ON farm_expenses (id);
CREATE INDEX IF NOT EXISTS ix_farm_expenses_user_id ON farm_expenses (user_id);

CREATE TABLE IF NOT EXISTS produce_lots (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	lot_code VARCHAR(40) NOT NULL, 
	share_token VARCHAR(80) NOT NULL, 
	is_public BOOLEAN NOT NULL, 
	commodity VARCHAR(100) NOT NULL, 
	variety VARCHAR(150) NOT NULL, 
	harvest_date VARCHAR(20) NOT NULL, 
	quantity_value FLOAT, 
	quantity_unit VARCHAR(40) NOT NULL, 
	approximate_origin_state VARCHAR(100) NOT NULL, 
	approximate_origin_district VARCHAR(100) NOT NULL, 
	standard_code VARCHAR(120) NOT NULL, 
	standard_title VARCHAR(255) NOT NULL, 
	standard_version VARCHAR(120) NOT NULL, 
	standard_source_url VARCHAR(500) NOT NULL, 
	quality_observations JSON NOT NULL, 
	criteria_evaluation JSON NOT NULL, 
	indicative_grade VARCHAR(100) NOT NULL, 
	evidence_status VARCHAR(40) NOT NULL, 
	evidence_notes TEXT, 
	supporting_document_id INTEGER, 
	verified_by_name VARCHAR(150), 
	verified_by_role VARCHAR(120), 
	verification_reference VARCHAR(120), 
	verified_at TIMESTAMP WITHOUT TIME ZONE, 
	market_context_snapshot JSON, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	updated_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	FOREIGN KEY(supporting_document_id) REFERENCES uploaded_documents (id)
);
CREATE INDEX IF NOT EXISTS ix_produce_lots_commodity ON produce_lots (commodity);
CREATE INDEX IF NOT EXISTS ix_produce_lots_id ON produce_lots (id);
CREATE UNIQUE INDEX IF NOT EXISTS ix_produce_lots_lot_code ON produce_lots (lot_code);
CREATE UNIQUE INDEX IF NOT EXISTS ix_produce_lots_share_token ON produce_lots (share_token);
CREATE INDEX IF NOT EXISTS ix_produce_lots_user_id ON produce_lots (user_id);

-- Additional composite query indexes ensured at runtime:
CREATE INDEX IF NOT EXISTS ix_produce_lots_user_id_id ON produce_lots (user_id, id);
CREATE INDEX IF NOT EXISTS ix_conv_msgs_conv_created ON conversation_messages (conversation_id, created_at);
CREATE INDEX IF NOT EXISTS ix_market_obs_commodity_district ON market_observations (commodity_name, district);
CREATE INDEX IF NOT EXISTS ix_crop_plans_user_id_id ON crop_plans (user_id, id);
CREATE INDEX IF NOT EXISTS ix_uploaded_docs_user_id_id ON uploaded_documents (user_id, id);
