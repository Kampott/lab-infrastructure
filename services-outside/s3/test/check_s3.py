import os
import boto3
from dotenv import load_dotenv
from botocore.exceptions import EndpointConnectionError, ClientError

load_dotenv()

S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://labid-s3:9000")
ACCESS_KEY = os.getenv("MINIO_NEW_USER", "DataBOSS")
SECRET_KEY = os.getenv("MINIO_NEW_PASSWORD")


def check_minio_connection():
    if not SECRET_KEY:
        print("❌ Ошибка: Переменная MINIO_NEW_PASSWORD не найдена в .env файле.")
        return

    print(f"🔄 Попытка подключения к S3 на {S3_ENDPOINT}...")

    s3_client = boto3.client(
        's3',
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=ACCESS_KEY,
        aws_secret_access_key=SECRET_KEY,
        region_name='us-east-1'
    )

    try:
        response = s3_client.list_buckets()
        print("✅ Подключение успешно установлено!")

        buckets = response.get('Buckets', [])

        if not buckets:
            print("ℹ️ Доступных бакетов пока нет. Хотите создать тестовый?")
            create_test = input("Создать бакет 'test-bucket'? (y/n): ").strip().lower()
            if create_test == 'y':
                s3_client.create_bucket(Bucket='test-bucket')
                print("🆕 Бакет 'test-bucket' успешно создан!")
        else:
            print("\n📋 Список доступных бакетов:")
            for bucket in buckets:
                print(f"  • {bucket['Name']}")

    except EndpointConnectionError:
        print(f"❌ Ошибка: Не удалось связаться с сервером {S3_ENDPOINT}.")
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == "InvalidAccessKeyId":
            print(f"❌ Ошибка: Неверный логин ACCESS_KEY ({ACCESS_KEY}).")
        elif error_code == "SignatureDoesNotMatch":
            print("❌ Ошибка: Неверный пароль SECRET_KEY.")
        elif error_code == "AccessDenied":
            print("❌ Ошибка: У пользователя нет прав на просмотр списка бакетов.")
        else:
            print(f"❌ Произошла ошибка S3: {e}")
    except Exception as e:
        print(f"❌ Непредвиденная ошибка: {e}")


if __name__ == "__main__":
    check_minio_connection()
