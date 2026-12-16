# SNAPR shot simulator: make (in firmware/sim), then ./snapr_sim   (./snapr_sim --help for options)
CXX ?= c++
CXXFLAGS ?= -O1 -g -std=c++17 -Wall -Wno-unused-function -Wno-unused-variable -Wno-format-security
SRC = sim.cpp main.cpp target_main.cpp target_capture.cpp target_radio.cpp target_gps.cpp target_solver.cpp \
      target_tilt.cpp bench_main.cpp bench_capture.cpp bench_radio.cpp bench_gps.cpp \
      ota_test.cpp target_ota.cpp bench_ota.cpp
DEPS = $(wildcard *.h fake/*.h fake/driver/*.h ../SnaprTarget/*.ino ../SnaprTarget/*.cpp ../SnaprTarget/*.h \
       ../SnaprBench/*.ino ../SnaprBench/*.cpp ../SnaprBench/*.h)

snapr_sim: $(SRC) $(DEPS)
	$(CXX) $(CXXFLAGS) -Ifake -pthread $(SRC) -o $@

clean:
	rm -f snapr_sim
