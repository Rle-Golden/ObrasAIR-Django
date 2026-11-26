drop database obras_air;

create database obras_air;
use obras_air;

create table rol (
	-- Identificacion 
	id_rol int auto_increment,
    tipo_rol enum (	
		"Administrador", 
		"Representante de empresa", 
		"Candidato"
	) not null,
	estado_rol tinyint default 1 not null,
    
    primary key (id_rol)
);

create table usuario (
	-- Identificacion
	id_usuario bigint auto_increment,
    tipo_documento enum (
        '(CC) Cedula de Ciudadania',
        '(CE) Cedula de Extranjeria',
        '(PA) Pasaporte',
        '(PPT) Permiso de Proteccion Temporal',
        '(PEP) Permiso Especial de Permanencia'
    ) not null,
    numero_documento bigint not null,
    usuario_id_rol int not null,
    
    -- Persona
    primer_nombre varchar(20) not null,
    segundo_nombre varchar(20) null,
    primer_apellido varchar(20) not null,
    segundo_apellido varchar(20) null,
    email_usuario varchar(120) not null,
    telefono_usuario bigint not null,
    
    -- Seguridad
    direccion_usuario varchar(120) not null,
    password_usuario varchar(200) not null,
    estado_usuario tinyint default 1 not null, 
    
    primary key (id_usuario),
    unique (numero_documento, email_usuario), 
    
    constraint usuario_fk_rol foreign key (usuario_id_rol) references rol (id_rol)
);

create table empresa(
	-- Identificacion
	id_empresa bigint auto_increment,
    nit_empresa bigint not null,
    nombre_comercial varchar(50) not null,
    razon_social varchar(150) not null,
    departamento enum(
		"Amazonas",
        "Antioquia",
        "Arauca",
        "Atlántico",
        "Bogotá D.C.",
        "Bolívar",
        "Boyacá",
		"Caldas",
        "Caquetá",
        "Casanare",
        "Cauca",
        "Cesar",
        "Chocó",
        "Córdoba",
        "Cundinamarca",
		"Guainía",
        "Guaviare",
        "Huila",
        "La Guajira",
        "Magdalena",
        "Meta",
        "Nariño",
		"Norte de Santander",
        "Putumayo",
        "Quindío",
        "Risaralda",
		"San Andrés y Providencia",
        "Santander",
        "Sucre",
        "Tolima",
        "Valle del Cauca",
		"Vaupés",
        "Vichada"
	) not null,
	ciudad varchar(60) not null,
    
    -- Contacto
    telefono_empresa bigint not null,
    email_empresa varchar(120) not null,
    direccion_empresa varchar(120) not null,
    estado_empresa tinyint default 1 not null,
    
    primary key (id_empresa),
    unique (nit_empresa)
);

create table representante_empresa(
	-- Identificacion
    id_representante_empresa bigint auto_increment,
    representante_id_usuario bigint not null,
    representante_nit_empresa bigint not null,
    cargo_representante varchar(50) not null,
	estado_representante tinyint not null default 1,
    
    primary key (id_representante_empresa),
    unique (representante_id_usuario, representante_nit_empresa),
    
    constraint representante_fk_usuario foreign key (representante_id_usuario) references usuario (id_usuario),
    constraint representante_fk_empresa foreign key (representante_nit_empresa) references empresa (id_empresa)
);

create table oferta_empleo (
	-- Identificacion
    id_oferta_empleo bigint auto_increment,
    nit_empresa bigint not null,
    
    -- Descripcion
    nombre_oferta varchar(120) not null,
    descripcion_oferta varchar(400) not null,
    requisitos_oferta varchar(200) not null,
    jornada_laboral enum ("Tiempo Completo", "Medio Tiempo", "Por Horas") not null,
    tiempo_horas int null,
    tipo_contrato enum ("Termino Fijo", "Termino Indefinido", "Prestacion De Servicios", "Obra O Labor", "Aprendizaje") not null,
    salario_oferta bigint not null,
    direccion_oferta varchar(125) not null,
    
    -- Estado
    fecha_oferta_creacion timestamp default current_timestamp,
    fecha_oferta_cierre datetime not null,
    estado_oferta tinyint not null default 1,
    
    primary key (id_oferta_empleo),
    
    constraint oferta_fk_empresa foreign key (nit_empresa) references empresa (nit_empresa)
);

create table postulacion (
	-- Identificacion
    id_postulacion bigint auto_increment,
    postulacion_id_usuario bigint not null,
    postulacion_id_oferta bigint not null,
    
    -- Estado
    estado_postulacion enum(
        "enviada", 
        "en_revision",
        "preseleccionada",
        "entrevista", 
        "rechazada", 
        "contratado", 
        "retirada"
    ) not null default "enviada",
    fecha_postulacion datetime not null default current_timestamp,
    fecha_actualizacion datetime not null default current_timestamp on update current_timestamp,
    
    primary key (id_postulacion),
    unique (postulacion_id_usuario, postulacion_id_oferta),
    
    constraint postulacion_fk_usuario foreign key (postulacion_id_usuario) references usuario (id_usuario),
    constraint postulacion_fk_oferta foreign key (postulacion_id_oferta) references oferta_empleo (id_oferta_empleo)
);

create table hoja_vida (
	-- Identificacion
    numero_documento bigint not null,
    ruta_archivo varchar(250) not null,
    nombre_archivo varchar(150) not null,
    fecha_subida timestamp default current_timestamp,
    
    primary key (numero_documento),
    
    constraint hoja_vida_fk_usuario foreign key (numero_documento) references usuario (numero_documento)
);
