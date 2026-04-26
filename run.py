"""
财务模型知识图谱系统启动脚本

使用方法:
1. 安装依赖: pip install -r requirements.txt
2. 启动Neo4j: neo4j console
3. 运行测试: python run_tests.py
4. 启动界面: streamlit run app/main_app.py
"""

import os
import sys


def install_dependencies():
    """安装依赖"""
    print("安装依赖...")
    
    dependencies = [
        "openpyxl",      # Excel解析
        "neo4j",         # Neo4j驱动
        "streamlit",     # Web界面
        "pyvis",         # 图谱可视化
        "plotly",        # 图表
        "pandas"         # 数据处理
    ]
    
    import subprocess
    
    for dep in dependencies:
        print(f"  安装 {dep}...")
        subprocess.run(["pip", "install", dep], capture_output=True)
    
    print("依赖安装完成")


def run_phase1_tests():
    """运行第一阶段测试"""
    print("\n" + "=" * 60)
    print("第一阶段测试: Excel解析")
    print("=" * 60)
    
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    from tests.test_phase1 import run_all_tests
    run_all_tests()


def run_phase2_tests():
    """运行第二阶段测试"""
    print("\n" + "=" * 60)
    print("第二阶段测试: 图谱构建")
    print("=" * 60)
    
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    from tests.test_phase2 import run_all_tests
    run_all_tests()


def run_phase3_tests():
    """运行第三阶段测试"""
    print("\n" + "=" * 60)
    print("第三阶段测试: Neo4j存储")
    print("=" * 60)
    
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    from tests.test_phase3 import run_all_tests
    run_all_tests()


def run_all_tests():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("运行所有测试")
    print("=" * 60)
    
    results = {
        "Phase 1": run_phase1_tests(),
        "Phase 2": run_phase2_tests(),
        "Phase 3": run_phase3_tests()
    }
    
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    for phase, passed in results.items():
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {phase}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n[OK] 所有测试通过!")
    else:
        print("\n[WARN] 有测试失败")


def start_streamlit():
    """启动Streamlit界面"""
    print("\n启动Streamlit界面...")
    
    import subprocess
    
    app_path = os.path.join(os.path.dirname(__file__), "app", "main_app.py")
    
    subprocess.run(["streamlit", "run", app_path])


def main():
    """主菜单"""
    print("\n" + "=" * 60)
    print("财务模型知识图谱系统")
    print("=" * 60)
    
    print("\n可用命令:")
    print("  1. 安装依赖")
    print("  2. 运行第一阶段测试")
    print("  3. 运行第二阶段测试")
    print("  4. 运行第三阶段测试")
    print("  5. 运行所有测试")
    print("  6. 启动Streamlit界面")
    print("  0. 退出")
    
    while True:
        choice = input("\n请输入命令编号: ")
        
        if choice == "1":
            install_dependencies()
        elif choice == "2":
            run_phase1_tests()
        elif choice == "3":
            run_phase2_tests()
        elif choice == "4":
            run_phase3_tests()
        elif choice == "5":
            run_all_tests()
        elif choice == "6":
            start_streamlit()
        elif choice == "0":
            print("退出")
            break
        else:
            print("无效命令")


if __name__ == "__main__":
    # 如果有参数，直接执行对应命令
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        
        if arg == "install":
            install_dependencies()
        elif arg == "test":
            run_all_tests()
        elif arg == "test1":
            run_phase1_tests()
        elif arg == "test2":
            run_phase2_tests()
        elif arg == "test3":
            run_phase3_tests()
        elif arg == "web":
            start_streamlit()
        else:
            main()
    else:
        main()