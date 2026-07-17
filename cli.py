import argparse
import sys
import os
from core import load_image, save_image, embed_message, extract_message

def main():
    parser = argparse.ArgumentParser(
        description="Встраивание и извлечение сообщений в изображениях (LSB-стеганография)"
    )
    subparsers = parser.add_subparsers(dest='command', required=True, help='Режим работы')

    enc_parser = subparsers.add_parser('encode', help='Встраивание сообщения')
    enc_parser.add_argument('--input', required=True, help='Путь к исходному изображению')
    enc_parser.add_argument('--output', required=True, help='Путь для сохранения результата')
    enc_parser.add_argument('--message', help='Текст сообщения')
    enc_parser.add_argument('--message-file', help='Файл с текстом сообщения')
    enc_parser.add_argument('--password', help='Пароль для шифрования (опционально)')
    enc_parser.add_argument('--compress', action='store_true', help='Сжать данные перед встраиванием')
    enc_parser.add_argument('--checksum', action='store_true', help='Добавить контрольную сумму CRC32')
    enc_parser.add_argument('--use-alpha', action='store_true', help='Использовать альфа-канал (если есть)')
    enc_parser.add_argument('--start-channel', type=int, default=0,
                            help='Индекс первого канала для встраивания (0=R,1=G,2=B,3=A)')

    dec_parser = subparsers.add_parser('decode', help='Извлечение сообщения')
    dec_parser.add_argument('--input', required=True, help='Путь к изображению со встроенным сообщением')
    dec_parser.add_argument('--output', help='Файл для сохранения извлечённого текста (если не указан, вывод в консоль)')
    dec_parser.add_argument('--password', help='Пароль для расшифровки (если использовался)')
    dec_parser.add_argument('--use-alpha', action='store_true', help='Использовать альфа-канал (если есть)')
    dec_parser.add_argument('--start-channel', type=int, default=0,
                            help='Индекс первого канала (должен совпадать с использованным при встраивании)')

    args = parser.parse_args()

    if args.command == 'encode':
        if args.message is None and args.message_file is None:
            print("Ошибка: для encode укажите --message или --message-file", file=sys.stderr)
            sys.exit(1)
        if args.message is not None and args.message_file is not None:
            print("Ошибка: укажите только один из --message или --message-file", file=sys.stderr)
            sys.exit(1)

        if args.message_file:
            try:
                with open(args.message_file, 'r', encoding='utf-8') as f:
                    message = f.read()
            except Exception as e:
                print(f"Ошибка чтения файла {args.message_file}: {e}", file=sys.stderr)
                sys.exit(1)
        else:
            message = args.message

        try:
            img = load_image(args.input)
            result = embed_message(
                img,
                message,
                password=args.password,
                compress=args.compress,
                add_checksum=args.checksum,
                start_channel=args.start_channel,
                use_alpha=args.use_alpha
            )
            save_image(result, args.output)
            print(f"Сообщение успешно встроено в {args.output}")
        except Exception as e:
            print(f"Ошибка при встраивании: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == 'decode':
        try:
            img = load_image(args.input)
            message = extract_message(
                img,
                password=args.password,
                start_channel=args.start_channel,
                use_alpha=args.use_alpha
            )
            if args.output:
                with open(args.output, 'w', encoding='utf-8') as f:
                    f.write(message)
                print(f"Сообщение сохранено в {args.output}")
            else:
                print(message)
        except Exception as e:
            print(f"Ошибка при извлечении: {e}", file=sys.stderr)
            sys.exit(1)

if __name__ == '__main__':
    main()