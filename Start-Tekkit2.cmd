@echo off
setlocal
cd /d "%~dp0server"
for /d %%J in ("%~dp0runtime\jdk8*-jre") do set "JAVA8=%%~fJ\bin\java.exe"
"%JAVA8%" -Xms512M -Xmx3G -XX:+UseG1GC -jar forge-1.12.2-14.23.5.2860.jar nogui
