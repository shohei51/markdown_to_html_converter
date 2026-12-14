import sys

import markdown


def main():
    input_path = sys.argv[1]
    output_path = sys.argv[2]

    with open(input_path, encoding="utf-8") as file:
        text = file.read()

    html = markdown.markdown(text)

    with open(output_path, "w", encoding="utf-8") as file:
        file.write(html + "\n")


if __name__ == "__main__":
    main()
