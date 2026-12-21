cmake_minimum_required(VERSION 3.16)
project(TalkForgeTests LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
enable_testing()
add_executable(routing-test tests/routing_test.cpp)
target_include_directories(routing-test PRIVATE framework)
target_link_libraries(routing-test PRIVATE ${CMAKE_DL_LIBS} pthread rt)
# Use scripts/build.py --native first: tests deliberately load independent DSOs.
add_test(NAME routing COMMAND routing-test
    "${CMAKE_SOURCE_DIR}/plugins/TalkForge Send/build/native/talkforge-send.so"
    "${CMAKE_SOURCE_DIR}/plugins/TalkForge/build/native/talkforge.so")
