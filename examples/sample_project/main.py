"""示例项目入口文件。"""

import utils
from services.user_service import UserService
from utils import format_message


def main() -> None:
    """运行示例项目。"""
    user_service = UserService()
    user_name = user_service.get_user()
    print(format_message(user_name))
    print(utils.format_message(user_service.create_user("New User")))


if __name__ == "__main__":
    main()
