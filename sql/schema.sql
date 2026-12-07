-- =====================================================================
-- DSCI 551 Project: Flights and Weather at LA Airports
-- schema.sql  -  creates the 8-table relational schema (MySQL 8.0.18+)
--
-- Tables are created parent-first so every FOREIGN KEY points at a
-- table that already exists. The loader also fills them in this order.
-- =====================================================================

DROP DATABASE IF EXISTS la_flights;
CREATE DATABASE la_flights CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE la_flights;

-- ---------- Lookup / dimension tables ----------

-- Every airport that appears as an origin or destination of an LA flight.
CREATE TABLE airport (
    airport_code   CHAR(3)       NOT NULL,
    airport_name   VARCHAR(100)  NOT NULL,
    city           VARCHAR(60),
    state          CHAR(2),
    latitude       DECIMAL(8,5),
    longitude      DECIMAL(8,5),
    elevation_ft   SMALLINT,
    is_la_airport  BOOLEAN       NOT NULL DEFAULT FALSE,
    PRIMARY KEY (airport_code)
);

-- Airlines (BTS reporting carrier code -> name).
CREATE TABLE carrier (
    carrier_code   VARCHAR(3)    NOT NULL,
    carrier_name   VARCHAR(100)  NOT NULL,
    PRIMARY KEY (carrier_code)
);

-- Aircraft make/model from the FAA ACFTREF file.
CREATE TABLE aircraft_model (
    model_code     CHAR(7)       NOT NULL,
    manufacturer   VARCHAR(40),
    model          VARCHAR(40),
    num_engines    TINYINT,
    num_seats      SMALLINT,
    PRIMARY KEY (model_code)
);

-- One row per tail number seen in the flights. Tail numbers that are not
-- in the FAA registry still get a row (model_code and year_mfr are NULL),
-- so the flight -> aircraft foreign key always holds.
CREATE TABLE aircraft (
    tail_number    VARCHAR(7)    NOT NULL,
    model_code     CHAR(7)       NULL,
    year_mfr       SMALLINT      NULL,
    PRIMARY KEY (tail_number),
    CONSTRAINT fk_aircraft_model FOREIGN KEY (model_code)
        REFERENCES aircraft_model (model_code)
);

-- Four-row lookup: A carrier, B weather, C NAS, D security.
CREATE TABLE cancellation_reason (
    code           CHAR(1)       NOT NULL,
    description    VARCHAR(40)   NOT NULL,
    PRIMARY KEY (code)
);

-- ---------- Fact table ----------

-- One row per scheduled flight that departs from or arrives at an LA airport.
-- flight_id is a narrow surrogate key: InnoDB copies the primary key into every
-- secondary index, so a 4-byte INT keeps all of flight's indexes small.
-- The natural key (date, carrier, number, origin) is kept as a UNIQUE constraint.
-- sched_dep is in the ORIGIN airport's local time and sched_arr is in the
-- DESTINATION airport's local time (that is how BTS reports them).
CREATE TABLE flight (
    flight_id          INT UNSIGNED       NOT NULL AUTO_INCREMENT,
    flight_date        DATE               NOT NULL,
    carrier_code       VARCHAR(3)         NOT NULL,
    flight_number      SMALLINT UNSIGNED  NOT NULL,
    tail_number        VARCHAR(7)         NULL,
    origin_code        CHAR(3)            NOT NULL,
    dest_code          CHAR(3)            NOT NULL,
    sched_dep          DATETIME           NOT NULL,
    sched_arr          DATETIME           NOT NULL,
    dep_delay_min      SMALLINT           NULL,
    arr_delay_min      SMALLINT           NULL,
    taxi_out_min       SMALLINT           NULL,
    taxi_in_min        SMALLINT           NULL,
    air_time_min       SMALLINT           NULL,
    distance_mi        SMALLINT           NULL,
    cancelled          BOOLEAN            NOT NULL DEFAULT FALSE,
    cancellation_code  CHAR(1)            NULL,
    diverted           BOOLEAN            NOT NULL DEFAULT FALSE,
    PRIMARY KEY (flight_id),
    CONSTRAINT uq_flight_natural UNIQUE (flight_date, carrier_code, flight_number, origin_code),
    CONSTRAINT chk_flight_route CHECK (origin_code <> dest_code),
    CONSTRAINT fk_flight_carrier FOREIGN KEY (carrier_code) REFERENCES carrier (carrier_code),
    CONSTRAINT fk_flight_origin  FOREIGN KEY (origin_code)  REFERENCES airport (airport_code),
    CONSTRAINT fk_flight_dest    FOREIGN KEY (dest_code)    REFERENCES airport (airport_code),
    CONSTRAINT fk_flight_tail    FOREIGN KEY (tail_number)  REFERENCES aircraft (tail_number),
    CONSTRAINT fk_flight_cancel  FOREIGN KEY (cancellation_code) REFERENCES cancellation_reason (code)
);

-- ---------- Dependent tables ----------

-- Delay minutes by cause. BTS only reports causes for flights that arrived
-- 15+ minutes late, so most flights have no row here (a 1 : 0..1 relationship).
-- Splitting these 5 mostly-empty columns out keeps flight rows shorter.
CREATE TABLE delay_cause (
    flight_id          INT UNSIGNED  NOT NULL,
    carrier_min        SMALLINT      NOT NULL DEFAULT 0,
    weather_min        SMALLINT      NOT NULL DEFAULT 0,
    nas_min            SMALLINT      NOT NULL DEFAULT 0,
    security_min       SMALLINT      NOT NULL DEFAULT 0,
    late_aircraft_min  SMALLINT      NOT NULL DEFAULT 0,
    PRIMARY KEY (flight_id),
    CONSTRAINT fk_delay_flight FOREIGN KEY (flight_id) REFERENCES flight (flight_id)
);

-- Hourly weather at each LA airport, in LOCAL time (America/Los_Angeles).
-- A weak entity: identified by its airport plus the hour.
-- Flights are matched to it at query time on (airport, scheduled hour); there
-- is deliberately no stored foreign key from flight to weather_hour.
CREATE TABLE weather_hour (
    airport_code     CHAR(3)           NOT NULL,
    obs_time         DATETIME          NOT NULL,
    temperature_c    DECIMAL(4,1),
    precip_mm        DECIMAL(5,2),
    rain_mm          DECIMAL(5,2),
    weather_code     TINYINT UNSIGNED,
    cloud_cover_pct  TINYINT UNSIGNED,
    wind_speed_kmh   DECIMAL(5,1),
    wind_gust_kmh    DECIMAL(5,1),
    humidity_pct     TINYINT UNSIGNED,
    PRIMARY KEY (airport_code, obs_time),
    CONSTRAINT fk_weather_airport FOREIGN KEY (airport_code) REFERENCES airport (airport_code)
);
