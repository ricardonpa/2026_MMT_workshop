Steps = 0
DAV = 0 
RMM = 0

with open('OSZICAR') as file:
	for line in file:
		txt = line.split()
		if txt[0]=="DAV:":
			DAV += 1
		elif txt[0]=="RMM:":
			RMM += 1
		elif txt[1]=="F=":
			Steps += 1

Ite = DAV + RMM

print('Steps = {}, Iterations= {} (DAV={}, RMM={})'.format(Steps, Ite, DAV, RMM))
