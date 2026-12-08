Repositório:	https://github.com/Kosgladx/sistema-reservas-observabilidade

Video:		https://drive.google.com/file/d/1VGqmMwEsq-UwKKtApyD0s7zJR07W7mAY/view?usp=drive_link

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

