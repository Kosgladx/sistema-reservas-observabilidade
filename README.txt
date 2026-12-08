Repositório:	https://github.com/Kosgladx/sistema-reservas-observabilidade

Video:		https://drive.google.com/file/d/1iQk9Md0G7nQpY1JC5G-A7WpSeyBynG85/view?usp=drive_link

Requer Docker Desktop

Subir serviços para o docker:	
	docker compose up -d --build

Parar containers:	
	docker compose down

Containers ativos:
	docker compose ps

Logs:	
	docker compose logs -f web

URLs:
	App:		http://localhost:8000
	Prometheus:	http://localhost:9090
	Grafana:	http://localhost:3000

