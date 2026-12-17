"""Изолированная функциональная проверка. Запуск из корня проекта."""
import os
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient


def main() -> None:
    with TemporaryDirectory() as folder:
        os.environ["SPYBASE_DB"] = os.path.join(folder, "test.db")
        from spybase import api, collector

        try:
            rep = collector.collect(api.con, collector.load_json("data/demo_ads.json"))
            print("Учебный прогон. Новые, повторные, отклонённые:", rep.new_ads, rep.updated, rep.rejected)
            with TestClient(api.app, headers={"X-User": "demo_user"}) as client:
                assert client.get("/").status_code == 200
                assert client.get("/api/activity").json() == {}
                assert client.get("/api/ads").json()["total"] == 38
                page = client.get("/api/ads?country=PL").json()
                assert page["total"] == 4
                ad = page["items"][0]["id"]
                assert client.get(f"/api/ads/{ad}").status_code == 200
                url = f"/api/favorites/{ad}"
                assert client.post(url).json()["added"]
                assert not client.post(url).json()["added"]
                assert client.delete(url).status_code == 200
                assert client.get("/api/ads?country=US").status_code == 400
                result = client.get("/api/activity").json()
                assert result == dict.fromkeys(["catalog", "filter", "card", "add", "remove"], 1)
                print("Тестовые события:", result)
        finally:
            api.con.close()


if __name__ == "__main__":
    main()
